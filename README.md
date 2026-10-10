# Trade Trace

Python-first hackathon prototype for tracking OTC trades across Booking, Settlement, and Confirmation.

## Repository layout

- `backend/` - FastAPI API, SQLite persistence, and lifecycle processing.
- `adapter/` - CSV parsing, normalization, and API publishing.
- `sla/` - SLA rules and completed-hop evaluation.
- `frontend/` - Angular application workspace.
- `data/config/` - Onboarding and topology configuration supplied by the challenge.
- `data/events/` - Normal Booking, Settlement, and Confirmation event feeds.
- `data/scenarios/` - Duplicate, missing-data, and chaos test scenarios.
- `docs/architecture/` - Current and archived technical plans.
- `docs/problem-statement/` - Original challenge document.

The current implementation plan is [docs/architecture/MVP_TECHNICAL_BLUEPRINT.md](docs/architecture/MVP_TECHNICAL_BLUEPRINT.md).

## Initial backend setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m backend.scripts.init_db
uvicorn backend.app.main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the generated API documentation.
