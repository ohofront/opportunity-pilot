from pathlib import Path

from backend.engine.ledger import EventLedger
from backend.main import create_app


ROOT = Path(__file__).resolve().parents[1]

ledger = EventLedger(
    db_path=ROOT / "data" / "demo.db"
)

app = create_app(ledger=ledger)