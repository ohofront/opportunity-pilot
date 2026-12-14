from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.engine import approval
from backend.engine import event_processor
from backend.engine import executor

from backend.services import approval_store
from backend.services import approval_service

from backend.engine.ledger import EventLedger
from backend.main import create_app


ROOT = Path(__file__).resolve().parents[1]

REPLAY_TIME = "2026-12-14T20:00:00+09:00"

FIXED_NOW = datetime.fromisoformat(REPLAY_TIME)


def fixed_datetime():

    return FIXED_NOW


def fixed_iso_time():

    return FIXED_NOW.isoformat()


# Fixed clock overrides for the dedicated
# replay server process only.

event_processor.utc_now = fixed_iso_time

approval.utc_now = fixed_datetime

approval_store.utc_now = fixed_datetime

approval_service.utc_now = fixed_datetime

executor.utc_now = fixed_datetime


data_dir = ROOT / "data" / "replays"

data_dir.mkdir(
    parents=True,
    exist_ok=True,
)

session_id = str(uuid4())

database_path = (
    data_dir / f"replay-{session_id}.db"
)

ledger = EventLedger(
    db_path=database_path
)

app = create_app(
    ledger=ledger
)


@app.get("/api/v1/replay/info")
def replay_info():

    return {
        "mode": "FIXED_TIME_REPLAY",
        "replay_time": REPLAY_TIME,
        "session_id": session_id,
        "simulation": True,
        "external_actions_enabled": False,
        "model_mode": "LIVE",
        "isolated_database": True,
    }
