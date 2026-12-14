import json

from backend.engine.approval import (
    ActionProposal,
    ApprovalError,
    ApprovalStatus,
    canonical_json,
    utc_now,
    verify_payload,
)

from backend.engine.ledger import EventLedger


class ApprovalStore:

    def __init__(
        self,
        ledger: EventLedger | None = None,
    ):

        self.ledger = (
            ledger
            if ledger is not None
            else EventLedger()
        )

        self.initialize()

    def initialize(self):

        with self.ledger.connect() as conn:

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS approval_requests (
                    approval_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    opportunity_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    context_fingerprint TEXT NOT NULL,
                    proposal TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS approval_audit (
                    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    approval_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS
                    idx_approval_status
                ON approval_requests(status);

                CREATE INDEX IF NOT EXISTS
                    idx_approval_opportunity
                ON approval_requests(
                    opportunity_id
                );

                CREATE INDEX IF NOT EXISTS
                    idx_approval_audit
                ON approval_audit(
                    approval_id
                );
            """)

    def _audit(
        self,
        conn,
        approval_id: str,
        event_type: str,
        actor: str,
        details: dict,
    ):

        conn.execute(
            """
            INSERT INTO approval_audit (
                approval_id,
                event_type,
                actor,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                approval_id,
                event_type,
                actor,
                canonical_json(details),
                utc_now().isoformat(),
            ),
        )

    def create(
        self,
        proposal: ActionProposal,
    ) -> ActionProposal:

        if proposal.status != (
            ApprovalStatus.PENDING_APPROVAL
        ):

            raise ApprovalError(
                "New proposals must require approval."
            )

        if not verify_payload(proposal):

            raise ApprovalError(
                "Invalid payload fingerprint."
            )

        if proposal.expires_at <= utc_now():

            raise ApprovalError(
                "Approval request already expired."
            )

        if proposal.simulation is not True:

            raise ApprovalError(
                "Only simulated actions are supported."
            )

        with self.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute(
                """
                SELECT proposal
                FROM approval_requests
                WHERE idempotency_key = ?
                """,
                (proposal.idempotency_key,),
            ).fetchone()

            if existing is not None:

                return ActionProposal.model_validate_json(
                    existing["proposal"]
                )

            conn.execute(
                """
                INSERT INTO approval_requests (
                    approval_id,
                    user_id,
                    opportunity_id,
                    idempotency_key,
                    status,
                    payload_hash,
                    context_fingerprint,
                    proposal,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proposal.approval_id,
                    proposal.user_id,
                    proposal.opportunity_id,
                    proposal.idempotency_key,
                    proposal.status.value,
                    proposal.payload_hash,
                    proposal.context_fingerprint,
                    proposal.model_dump_json(),
                    proposal.created_at.isoformat(),
                    utc_now().isoformat(),
                ),
            )

            self._audit(
                conn=conn,
                approval_id=proposal.approval_id,
                event_type="APPROVAL_REQUESTED",
                actor="system",
                details={
                    "status": proposal.status.value,
                    "payload_hash": proposal.payload_hash,
                    "simulation": proposal.simulation,
                },
            )

        return proposal

    def get(
        self,
        approval_id: str,
    ) -> ActionProposal | None:

        with self.ledger.connect() as conn:

            row = conn.execute(
                """
                SELECT proposal
                FROM approval_requests
                WHERE approval_id = ?
                """,
                (approval_id,),
            ).fetchone()

        if row is None:

            return None

        return ActionProposal.model_validate_json(
            row["proposal"]
        )

    def list_requests(
        self,
        user_id: str,
        status: ApprovalStatus | None = None,
    ) -> list[ActionProposal]:

        query = """
            SELECT proposal
            FROM approval_requests
            WHERE user_id = ?
        """

        params = [user_id]

        if status is not None:

            query += " AND status = ?"

            params.append(
                ApprovalStatus(status).value
            )

        query += " ORDER BY created_at DESC"

        with self.ledger.connect() as conn:

            rows = conn.execute(
                query,
                params,
            ).fetchall()

        return [
            ActionProposal.model_validate_json(
                row["proposal"]
            )
            for row in rows
        ]

    def get_audit(
        self,
        approval_id: str,
    ) -> list[dict]:

        with self.ledger.connect() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM approval_audit
                WHERE approval_id = ?
                ORDER BY audit_id ASC
                """,
                (approval_id,),
            ).fetchall()

        return [
            {
                **dict(row),
                "details": json.loads(
                    row["details"]
                ),
            }
            for row in rows
        ]
