import hashlib
import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "opportunity_pilot.db"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fingerprint(data: dict) -> str:
    normalized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()



class ManagedConnection(sqlite3.Connection):
    """SQLite connection that closes after a transaction context."""

    def __exit__(self, exc_type, exc_value, traceback):

        try:

            return super().__exit__(
                exc_type,
                exc_value,
                traceback,
            )

        finally:

            self.close()


class EventLedger:

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.db_path, factory=ManagedConnection)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        with self.connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS opportunities (
                    opportunity_id TEXT PRIMARY KEY,
                    version INTEGER NOT NULL,
                    fingerprint TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS event_history (
                    event_id TEXT PRIMARY KEY,
                    opportunity_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    llm_called INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)

    def get_opportunity(
        self,
        opportunity_id: str,
    ) -> dict | None:

        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM opportunities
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

    def save_opportunity(
        self,
        opportunity: dict,
        decision: str,
    ):

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO opportunities (
                    opportunity_id,
                    version,
                    fingerprint,
                    payload,
                    decision,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)

                ON CONFLICT(opportunity_id)
                DO UPDATE SET
                    version = excluded.version,
                    fingerprint = excluded.fingerprint,
                    payload = excluded.payload,
                    decision = excluded.decision,
                    updated_at = excluded.updated_at
                """,
                (
                    opportunity["opportunity_id"],
                    opportunity["version"],
                    fingerprint(opportunity),
                    json.dumps(
                        opportunity,
                        ensure_ascii=False,
                    ),
                    decision,
                    utc_now(),
                ),
            )

    def record_event(
        self,
        event_id: str,
        opportunity_id: str,
        event_type: str,
        decision: str,
        reason: str,
        llm_called: bool,
    ):

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO event_history (
                    event_id,
                    opportunity_id,
                    event_type,
                    decision,
                    reason,
                    llm_called,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    opportunity_id,
                    event_type,
                    decision,
                    reason,
                    int(llm_called),
                    utc_now(),
                ),
            )

    def get_history(self) -> list[dict]:

        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM event_history
                ORDER BY created_at ASC
                """
            ).fetchall()

        return [dict(row) for row in rows]
