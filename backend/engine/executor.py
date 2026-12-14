import json
import re

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.engine.approval import (
    ActionType,
    ActionProposal,
    ApprovalError,
    ApprovalStatus,
    utc_now,
)

from backend.engine.ledger import fingerprint

from backend.services.approval_store import ApprovalStore
from backend.services.approval_service import ApprovalService
from backend.services.user_context import read_user_context
from backend.services.calendar_service import calculate_availability


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ActionExecutor:

    def __init__(
        self,
        store: ApprovalStore | None = None,
    ):

        self.store = (
            store if store is not None
            else ApprovalStore()
        )

        self.service = ApprovalService(
            store=self.store
        )

        self.initialize()

    def initialize(self):

        with self.store.ledger.connect() as conn:

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS simulated_calendar_events (
                    event_id TEXT PRIMARY KEY,
                    approval_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    opportunity_id TEXT NOT NULL,
                    event_index INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    start_at TEXT NOT NULL,
                    end_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(approval_id, event_index)
                );

                CREATE INDEX IF NOT EXISTS
                    idx_simulated_calendar_user
                ON simulated_calendar_events(user_id);
            """)

    def _validate_context(
        self,
        proposal: ActionProposal,
    ) -> dict:

        context = read_user_context(
            proposal.opportunity_id
        )

        if context.get("available") is not True:

            raise ApprovalError(
                "Current user context unavailable."
            )

        if (
            context.get("fingerprint")
            != proposal.context_fingerprint
        ):

            raise ApprovalError(
                "User context changed. New approval required."
            )

        data = context["data"]

        profile = data["user_profile"]

        if profile.get("user_id") != proposal.user_id:

            raise ApprovalError(
                "User context mismatch."
            )

        application = data["application_history"]

        if application.get("status") not in {
            "APPLIED",
            "IN_PROGRESS",
        }:

            raise ApprovalError(
                "Application is no longer active."
            )

        return data

    def _validate_opportunity(
        self,
        proposal: ActionProposal,
    ) -> dict:

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]+",
            proposal.opportunity_id,
        ):

            raise ApprovalError(
                "Invalid opportunity ID."
            )

        path = (
            PROJECT_ROOT
            / "fixtures"
            / "opportunities"
            / f"{proposal.opportunity_id}.json"
        )

        try:

            opportunity = json.loads(
                path.read_text(encoding="utf-8")
            )

            if (
                opportunity["opportunity_id"]
                != proposal.opportunity_id
            ):

                raise ApprovalError(
                    "Opportunity ID mismatch."
                )

            if opportunity.get("status") != "open":

                raise ApprovalError(
                    "Opportunity is no longer open."
                )

            if (
                fingerprint(opportunity)
                != proposal.payload.get(
                    "opportunity_fingerprint"
                )
            ):

                raise ApprovalError(
                    "Opportunity changed. New approval required."
                )

            if (
                opportunity["deadline"]
                != proposal.payload.get("deadline")
            ):

                raise ApprovalError(
                    "Opportunity deadline mismatch."
                )

            return opportunity

        except (OSError, ValueError, KeyError, TypeError) as exc:

            raise ApprovalError(
                "Opportunity information unavailable."
            ) from exc

    def _validate_events(
        self,
        conn,
        proposal: ActionProposal,
        context: dict,
        opportunity: dict,
    ) -> list[dict]:

        events = proposal.payload.get("events")

        if not isinstance(events, list) or not events:

            raise ApprovalError(
                "Calendar events are required."
            )

        if len(events) > 100:

            raise ApprovalError(
                "Too many calendar events."
            )

        profile = context["user_profile"]

        preferences = profile.get("preferences", {})

        weekly_limit = preferences.get(
            "max_weekly_hours",
            profile.get("max_weekly_hours"),
        )

        now = utc_now()

        availability = calculate_availability(
            deadline=opportunity["deadline"],
            user_id=proposal.user_id,
            now=now.isoformat(),
            max_weekly_hours=weekly_limit,
        )

        if availability.get("available") is not True:

            raise ApprovalError(
                "Calendar availability could not be verified."
            )

        if availability.get("deadline_passed") is True:

            raise ApprovalError(
                "Opportunity deadline has passed."
            )

        available_slots = [
            (
                datetime.fromisoformat(slot["start"]),
                datetime.fromisoformat(slot["end"]),
            )
            for slot in availability["available_slots"]
        ]

        existing_rows = conn.execute(
            """
            SELECT start_at, end_at
            FROM simulated_calendar_events
            WHERE user_id = ?
            """,
            (proposal.user_id,),
        ).fetchall()

        existing_intervals = [
            (
                datetime.fromisoformat(row["start_at"]),
                datetime.fromisoformat(row["end_at"]),
            )
            for row in existing_rows
        ]

        validated = []

        for event in events:

            try:

                title = event["title"]

                if (
                    not isinstance(title, str)
                    or not title.strip()
                    or len(title) > 200
                ):

                    raise ValueError("Invalid title")

                start = datetime.fromisoformat(
                    event["start"]
                )

                end = datetime.fromisoformat(
                    event["end"]
                )

                if (
                    start.tzinfo is None
                    or end.tzinfo is None
                    or end <= start
                    or start < now
                ):

                    raise ValueError("Invalid event interval")

            except (ValueError, KeyError, TypeError) as exc:

                raise ApprovalError(
                    "Invalid calendar event."
                ) from exc

            if not any(
                slot_start <= start
                and end <= slot_end
                for slot_start, slot_end
                in available_slots
            ):

                raise ApprovalError(
                    "Event is outside verified availability."
                )

            if any(
                start < existing_end
                and end > existing_start
                for existing_start, existing_end
                in existing_intervals
            ):

                raise ApprovalError(
                    "Calendar event conflict detected."
                )

            existing_intervals.append(
                (start, end)
            )

            validated.append({
                "title": title.strip(),
                "start": start.isoformat(),
                "end": end.isoformat(),
            })

        return validated

    def execute(
        self,
        approval_id: str,
        user_id: str,
    ) -> ActionProposal:

        blocked_reason = None
        executed = None

        with self.store.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            proposal = self.service._load_owned_proposal(
                conn,
                approval_id,
                user_id,
            )

            proposal = self.service._expire_if_needed(
                conn,
                proposal,
            )

            try:

                if proposal.status != ApprovalStatus.APPROVED:

                    raise ApprovalError(
                        "Execution requires an active approval."
                    )

                if proposal.simulation is not True:

                    raise ApprovalError(
                        "Real external actions are disabled."
                    )

                if proposal.action_type != (
                    ActionType.CREATE_CALENDAR_EVENTS
                ):

                    raise ApprovalError(
                        "Unsupported action type."
                    )

                context = self._validate_context(
                    proposal
                )

                opportunity = self._validate_opportunity(
                    proposal
                )

                events = self._validate_events(
                    conn,
                    proposal,
                    context,
                    opportunity,
                )

                if proposal.expires_at <= utc_now():

                    raise ApprovalError(
                        "Approval expired before execution."
                    )

            except ApprovalError as exc:

                blocked_reason = str(exc)

                self.store._audit(
                    conn=conn,
                    approval_id=proposal.approval_id,
                    event_type="EXECUTION_BLOCKED",
                    actor=user_id,
                    details={
                        "status": proposal.status.value,
                        "reason": blocked_reason,
                        "simulation": True,
                    },
                )

            else:

                self.store._audit(
                    conn=conn,
                    approval_id=proposal.approval_id,
                    event_type="EXECUTION_STARTED",
                    actor=user_id,
                    details={
                        "event_count": len(events),
                        "simulation": True,
                    },
                )

                created_event_ids = []

                for index, event in enumerate(events):

                    event_id = str(uuid4())

                    conn.execute(
                        """
                        INSERT INTO simulated_calendar_events (
                            event_id,
                            approval_id,
                            user_id,
                            opportunity_id,
                            event_index,
                            title,
                            start_at,
                            end_at,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            event_id,
                            proposal.approval_id,
                            user_id,
                            proposal.opportunity_id,
                            index,
                            event["title"],
                            event["start"],
                            event["end"],
                            utc_now().isoformat(),
                        ),
                    )

                    created_event_ids.append(
                        event_id
                    )

                now = utc_now()

                execution_result = {
                    "success": True,
                    "simulation": True,
                    "external_action_executed": False,
                    "simulated_action_executed": True,
                    "created_event_count": len(events),
                    "created_event_ids": created_event_ids,
                }

                executed = proposal.model_copy(
                    update={
                        "status": ApprovalStatus.EXECUTED,
                        "executed_at": now,
                        "execution_result": execution_result,
                    }
                )

                cursor = conn.execute(
                    """
                    UPDATE approval_requests
                    SET
                        status = ?,
                        proposal = ?,
                        updated_at = ?
                    WHERE approval_id = ?
                    AND status = ?
                    """,
                    (
                        ApprovalStatus.EXECUTED.value,
                        executed.model_dump_json(),
                        now.isoformat(),
                        approval_id,
                        ApprovalStatus.APPROVED.value,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Concurrent execution detected."
                    )

                self.store._audit(
                    conn=conn,
                    approval_id=approval_id,
                    event_type="EXECUTION_COMPLETED",
                    actor=user_id,
                    details=execution_result,
                )

        # Raise after committing the blocked audit record.
        if blocked_reason is not None:

            raise ApprovalError(
                blocked_reason
            )

        if executed is None:

            raise ApprovalError(
                "Execution did not complete."
            )

        return executed

    def list_calendar_events(
        self,
        user_id: str,
    ) -> list[dict]:

        with self.store.ledger.connect() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM simulated_calendar_events
                WHERE user_id = ?
                ORDER BY start_at ASC
                """,
                (user_id,),
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]
