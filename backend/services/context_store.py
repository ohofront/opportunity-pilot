import json

from backend.engine.ledger import EventLedger, utc_now


class ContextStore:

    def __init__(self, ledger: EventLedger):

        self.ledger = ledger

        with self.ledger.connect() as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_contexts (
                    opportunity_id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def get(self, opportunity_id: str) -> dict | None:

        with self.ledger.connect() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM user_contexts
                WHERE opportunity_id = ?
                """,
                (opportunity_id,),
            ).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["payload"] = json.loads(
            result["payload"]
        )

        return result

    def save(
        self,
        opportunity_id: str,
        context: dict,
    ) -> None:

        if context.get("available") is not True:
            raise ValueError("Unavailable user context")

        with self.ledger.connect() as conn:

            conn.execute(
                """
                INSERT INTO user_contexts (
                    opportunity_id,
                    fingerprint,
                    payload,
                    updated_at
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(opportunity_id)
                DO UPDATE SET
                    fingerprint = excluded.fingerprint,
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (
                    opportunity_id,
                    context["fingerprint"],
                    json.dumps(
                        context["data"],
                        ensure_ascii=False,
                    ),
                    utc_now(),
                ),
            )
