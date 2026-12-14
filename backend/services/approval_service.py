import hmac

from backend.engine.approval import (
    ActionProposal,
    ApprovalError,
    ApprovalStatus,
    utc_now,
    verify_payload,
)

from backend.services.approval_store import (
    ApprovalStore,
)


class ApprovalService:

    def __init__(
        self,
        store: ApprovalStore | None = None,
    ):

        self.store = (
            store
            if store is not None
            else ApprovalStore()
        )

    def _load_owned_proposal(
        self,
        conn,
        approval_id: str,
        user_id: str,
    ) -> ActionProposal:

        row = conn.execute(
            """
            SELECT *
            FROM approval_requests
            WHERE approval_id = ?
            AND user_id = ?
            """,
            (
                approval_id,
                user_id,
            ),
        ).fetchone()

        if row is None:

            raise ApprovalError(
                "Approval request not found."
            )

        proposal = (
            ActionProposal.model_validate_json(
                row["proposal"]
            )
        )

        # Check consistency between indexed fields
        # and the stored proposal snapshot.
        if (
            proposal.approval_id != row["approval_id"]
            or proposal.user_id != row["user_id"]
            or proposal.opportunity_id != row["opportunity_id"]
            or proposal.status.value != row["status"]
            or proposal.payload_hash != row["payload_hash"]
            or proposal.context_fingerprint
            != row["context_fingerprint"]
            or proposal.idempotency_key
            != row["idempotency_key"]
        ):

            raise ApprovalError(
                "Approval record integrity check failed."
            )

        if not verify_payload(proposal):

            raise ApprovalError(
                "Approval payload integrity check failed."
            )

        if proposal.simulation is not True:

            raise ApprovalError(
                "Only simulated actions are supported."
            )

        return proposal

    def _persist_transition(
        self,
        conn,
        proposal: ActionProposal,
        target: ApprovalStatus,
        actor: str,
        event_type: str,
        reason: str,
    ) -> ActionProposal:

        previous_status = proposal.status

        now = utc_now()

        updated = proposal.model_copy(
            update={
                "status": target,
                "decided_at": now,
                "decision_reason": reason,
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
                target.value,
                updated.model_dump_json(),
                now.isoformat(),
                proposal.approval_id,
                previous_status.value,
            ),
        )

        if cursor.rowcount != 1:

            raise ApprovalError(
                "Concurrent approval state change."
            )

        self.store._audit(
            conn=conn,
            approval_id=proposal.approval_id,
            event_type=event_type,
            actor=actor,
            details={
                "from_status": previous_status.value,
                "to_status": target.value,
                "reason": reason,
                "payload_hash": proposal.payload_hash,
            },
        )

        return updated

    def _expire_if_needed(
        self,
        conn,
        proposal: ActionProposal,
    ) -> ActionProposal:

        if (
            proposal.status in {
                ApprovalStatus.PENDING_APPROVAL,
                ApprovalStatus.APPROVED,
            }
            and proposal.expires_at <= utc_now()
        ):

            return self._persist_transition(
                conn=conn,
                proposal=proposal,
                target=ApprovalStatus.EXPIRED,
                actor="system",
                event_type="APPROVAL_EXPIRED",
                reason="Approval validity period expired.",
            )

        return proposal

    def approve(
        self,
        approval_id: str,
        user_id: str,
        expected_payload_hash: str,
    ) -> ActionProposal:

        if (
            not isinstance(expected_payload_hash, str)
            or not expected_payload_hash
        ):

            raise ApprovalError(
                "Expected payload hash is required."
            )

        with self.store.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            proposal = self._load_owned_proposal(
                conn,
                approval_id,
                user_id,
            )

            proposal = self._expire_if_needed(
                conn,
                proposal,
            )

            # Returning here commits the expiration.
            if proposal.status == ApprovalStatus.EXPIRED:

                return proposal

            if not hmac.compare_digest(
                proposal.payload_hash.encode("utf-8"),
                expected_payload_hash.encode("utf-8"),
            ):

                raise ApprovalError(
                    "Approval payload hash mismatch."
                )

            if proposal.status != (
                ApprovalStatus.PENDING_APPROVAL
            ):

                raise ApprovalError(
                    "Only pending requests can be approved."
                )

            return self._persist_transition(
                conn=conn,
                proposal=proposal,
                target=ApprovalStatus.APPROVED,
                actor=user_id,
                event_type="APPROVAL_APPROVED",
                reason="Explicit user approval.",
            )

    def reject(
        self,
        approval_id: str,
        user_id: str,
        reason: str = "User rejected the action.",
    ) -> ActionProposal:

        if (
            not isinstance(reason, str)
            or not reason.strip()
        ):

            raise ApprovalError(
                "Rejection reason is required."
            )

        with self.store.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            proposal = self._load_owned_proposal(
                conn,
                approval_id,
                user_id,
            )

            proposal = self._expire_if_needed(
                conn,
                proposal,
            )

            if proposal.status == ApprovalStatus.EXPIRED:

                return proposal

            if proposal.status != (
                ApprovalStatus.PENDING_APPROVAL
            ):

                raise ApprovalError(
                    "Only pending requests can be rejected."
                )

            return self._persist_transition(
                conn=conn,
                proposal=proposal,
                target=ApprovalStatus.REJECTED,
                actor=user_id,
                event_type="APPROVAL_REJECTED",
                reason=reason.strip(),
            )

    def refresh_status(
        self,
        approval_id: str,
        user_id: str,
    ) -> ActionProposal:

        with self.store.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            proposal = self._load_owned_proposal(
                conn,
                approval_id,
                user_id,
            )

            return self._expire_if_needed(
                conn,
                proposal,
            )

    def cancel(
        self,
        approval_id: str,
        user_id: str,
        reason: str = "User cancelled the action.",
    ) -> ActionProposal:

        if (
            not isinstance(reason, str)
            or not reason.strip()
        ):

            raise ApprovalError(
                "Cancellation reason is required."
            )

        with self.store.ledger.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            proposal = self._load_owned_proposal(
                conn,
                approval_id,
                user_id,
            )

            proposal = self._expire_if_needed(
                conn,
                proposal,
            )

            if proposal.status == ApprovalStatus.EXPIRED:

                return proposal

            if proposal.status not in {
                ApprovalStatus.PENDING_APPROVAL,
                ApprovalStatus.APPROVED,
            }:

                raise ApprovalError(
                    "Request cannot be cancelled."
                )

            return self._persist_transition(
                conn=conn,
                proposal=proposal,
                target=ApprovalStatus.CANCELLED,
                actor=user_id,
                event_type="APPROVAL_CANCELLED",
                reason=reason.strip(),
            )
