from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "backend" / "trade_trace.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

LIFECYCLE = ("BOOKING", "SETTLEMENT", "CONFIRMATION")
SLA_SECONDS = {
    ("BOOKING", "SETTLEMENT"): 30,
    ("SETTLEMENT", "CONFIRMATION"): 60,
}
