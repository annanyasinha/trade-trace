# Trade Trace - Phase 1 Blueprint

## 1. Phase 1 Goal

Build the smallest useful version of Trade Trace:

```text
Supplied CSV files
        |
        v
Python adapter
        |
        v
FastAPI backend <------> SQLite
      |
      +---- uses Python SLA module
      |
      +---- serves Angular dashboard and trade timeline
```

Phase 1 proves the core business flow:

- Import the supplied datasets.
- Reject malformed events.
- Ignore duplicate event IDs.
- Search by trade ID and version.
- Display events in chronological order.
- Show Booking, Settlement, and Confirmation progress.
- Highlight failures and lifecycle anomalies.
- Calculate SLA for completed lifecycle hops.
- Show basic dashboard totals.

## 2. Phase 1 Stack

| Area | Technology |
|---|---|
| Backend | Python 3.12 and FastAPI |
| Validation | Pydantic |
| Database | SQLite |
| ORM | SQLAlchemy |
| Adapter | Python standard-library `csv` module and httpx |
| SLA module | Python datetime calculations |
| Frontend | Angular and Angular Material |
| Backend tests | pytest |

SQLite is sufficient for the supplied dataset and requires no database installation. SQLAlchemy keeps the code portable so PostgreSQL can replace SQLite later without rewriting the application structure.

## 3. Not Included Yet

Do not build these in Phase 1:

- Docker.
- PostgreSQL.
- RabbitMQ or Kafka.
- File-system watcher service.
- SSE or WebSockets.
- Continuous SLA scheduler for trades whose next event has not arrived.
- Dynamic topology editor.
- Login or enterprise authentication.
- Load testing infrastructure.
- XML, DAT, and JSON file adapters.

These are Phase 2 or Phase 3 items after the basic flow works.

## 4. Clean Folder Structure

```text
Trade Trace/
├── README.md
├── MVP_TECHNICAL_BLUEPRINT.md
├── requirements.txt                # Shared Python dependencies
├── .gitignore
│
├── backend/
│   ├── __init__.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app and startup
│   │   ├── config.py               # Paths and lifecycle configuration
│   │   ├── database.py             # SQLite engine and session
│   │   ├── models.py               # SQLAlchemy tables
│   │   ├── schemas.py              # Pydantic request/response models
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── health.py
│   │   │   ├── events.py
│   │   │   ├── trades.py
│   │   │   ├── dashboard.py
│   │   │   └── alerts.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── ingestion.py
│   │       ├── lifecycle.py
│   │       └── payload_validation.py
│   ├── scripts/
│   │   └── init_db.py
│   └── tests/
│       ├── test_ingestion.py
│       ├── test_duplicates.py
│       ├── test_lifecycle.py
│       └── test_api.py
│
├── adapter/
│   ├── __init__.py
│   ├── main.py                     # CSV import command
│   ├── csv_parser.py               # Reads supplied CSV rows
│   ├── normalizer.py               # Builds the canonical event
│   ├── client.py                   # Calls the FastAPI ingestion API
│   └── tests/
│       ├── test_csv_parser.py
│       └── test_normalizer.py
│
├── sla/
│   ├── __init__.py
│   ├── evaluator.py                # Evaluates completed hop duration
│   ├── rules.py                    # SLA values and breach rules
│   ├── schemas.py                  # SLA input and result models
│   └── tests/
│       └── test_evaluator.py
│
├── frontend/
│   ├── package.json
│   ├── angular.json
│   └── src/
│       ├── main.ts
│       ├── styles.scss
│       ├── environments/
│       └── app/
│           ├── app.config.ts
│           ├── app.routes.ts
│           ├── core/
│           │   ├── api.service.ts
│           │   └── models.ts
│           ├── shared/
│           │   ├── lifecycle-stepper/
│           │   ├── status-chip/
│           │   └── payload-viewer/
│           └── features/
│               ├── dashboard/
│               ├── trade-search/
│               └── trade-detail/
│
└── data/                            # Supplied files; do not modify
    ├── config/
    │   └── trade-trace-onboarding.csv
    ├── events/
    │   ├── booking.csv
    │   ├── settlement.csv
    │   └── confirmation.csv
    └── scenarios/
        ├── duplicates.csv
        ├── missing_data.csv
        └── chaos.csv
```

The three Python responsibilities are now explicit:

- `backend/` owns APIs and persistence.
- `adapter/` owns source ingestion.
- `sla/` owns SLA calculations.

Avoid adding more services or infrastructure until a real need appears.

## 5. Python Dependencies

The root `requirements.txt` is shared by the three Python folders and initially needs only:

```text
fastapi
uvicorn[standard]
sqlalchemy
pydantic-settings
pytest
httpx
```

Pin exact versions after the project installs successfully.

Do not add pandas for runtime CSV ingestion. Python's `csv.DictReader` is enough.

## 6. Fixed Lifecycle Configuration

Keep the Phase 1 topology in `backend/app/config.py`:

```python
LIFECYCLE = ["BOOKING", "SETTLEMENT", "CONFIRMATION"]

SLA_SECONDS = {
    ("BOOKING", "SETTLEMENT"): 30,
    ("SETTLEMENT", "CONFIRMATION"): 60,
}
```

The database-backed topology editor comes later. A fixed configuration is enough to validate the supplied dataset and build the UI.

## 7. Canonical Event

Every CSV row is normalized to:

```json
{
  "eventId": "402d54a1-984f-4222-9177-d9f1d6f26f08",
  "tradeId": "TRD_1001",
  "version": "750",
  "sourceSystem": "SETTLEMENT",
  "eventStatus": "SETTLEMENT_FAILED",
  "timestamp": "2026-10-12T14:03:18Z",
  "payload": "trade_id:TRD_1001|version:750|STATUS:SETTLEMENT_FAILED"
}
```

Normalization rules:

- Convert the version to a three-digit string.
- Convert the source-system name to uppercase.
- Preserve the supplied event ID.
- Parse the timestamp as a timezone-aware value.
- Preserve the complete raw payload.

Validation rules:

- `eventId` must be a UUID.
- `tradeId` cannot be blank.
- `version` must contain one to three digits before normalization.
- `sourceSystem` must be Booking, Settlement, or Confirmation.
- `eventStatus` cannot be blank or `UNKNOWN`.
- `timestamp` must be valid.
- Inner payload trade ID, version, status, and timestamp must be checked when present.

## 8. Phase 1 Database

SQLite file location:

```text
backend/trade_trace.db
```

Add it to `.gitignore`.

Phase 1 needs only four tables.

### 8.1 `trade_events`

```sql
create table trade_events (
    event_id       text primary key,
    trade_id       text not null,
    version        text not null,
    source_system  text not null,
    event_status   text not null,
    occurred_at    text not null,
    received_at    text not null,
    payload        text not null,
    anomaly_type   text
);

create index trade_events_timeline_idx
    on trade_events (trade_id, version, occurred_at);
```

The `event_id` primary key makes ingestion idempotent.

### 8.2 `trade_states`

```sql
create table trade_states (
    trade_id             text not null,
    version              text not null,
    current_system       text,
    current_status       text,
    lifecycle_status     text not null,
    progress_percent     real not null default 0,
    expected_next_system text,
    has_anomaly          integer not null default 0,
    updated_at           text not null,
    primary key (trade_id, version)
);
```

Lifecycle values:

- `WAITING`
- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`

### 8.3 `rejected_events`

```sql
create table rejected_events (
    id              integer primary key autoincrement,
    event_id        text,
    trade_id        text,
    version         text,
    source_system   text,
    reason_code     text not null,
    reason_message  text not null,
    raw_event       text not null,
    received_at     text not null
);
```

Rejection reasons:

- `INVALID_EVENT`
- `MISSING_PAYLOAD_STATUS`
- `MISSING_PAYLOAD_TRADE_ID`
- `UNKNOWN_SOURCE_SYSTEM`
- `PAYLOAD_MISMATCH`

### 8.4 `sla_alerts`

```sql
create table sla_alerts (
    id               integer primary key autoincrement,
    trade_id         text not null,
    version          text not null,
    from_system      text not null,
    to_system        text not null,
    sla_seconds      integer not null,
    elapsed_seconds  integer not null,
    status           text not null default 'OPEN',
    created_at       text not null,
    unique (trade_id, version, from_system, to_system)
);
```

Phase 1 creates alerts only when both hop events exist and their timestamp difference exceeds the configured SLA. Detecting a missing next event through a recurring clock-based check comes in Phase 2.

## 9. Phase 1 Processing Logic

For each imported event:

1. Validate the outer CSV fields with Pydantic.
2. Normalize the version and source-system name.
3. Validate the inner payload.
4. If invalid, insert into `rejected_events`.
5. If `event_id` already exists, count it as a duplicate and continue.
6. Insert the accepted event.
7. Load all events for that trade/version ordered by source timestamp.
8. Compare their systems with the fixed lifecycle.
9. Flag repeated stages, backward movement, and unexpected transitions.
10. Recalculate and upsert `trade_states`.
11. Pass each completed hop to `sla/evaluator.py`.
12. Insert an `sla_alerts` row when elapsed time exceeds the configured limit.

Always build the timeline using:

```sql
order by occurred_at, event_id
```

This handles out-of-order arrival without an in-memory buffer.

## 10. Required APIs

Base path: `/api/v1`

FastAPI automatically provides Swagger UI at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | API and database health |
| `POST` | `/api/v1/events` | Ingest one canonical event |
| `GET` | `/api/v1/trades?tradeId={id}&version={version}` | Search trades |
| `GET` | `/api/v1/trades/{tradeId}/versions/{version}` | Current state |
| `GET` | `/api/v1/trades/{tradeId}/versions/{version}/timeline` | Ordered events |
| `GET` | `/api/v1/dashboard/summary` | Basic counts |
| `GET` | `/api/v1/dashboard/failures?limit=20` | Recent failed trades |
| `GET` | `/api/v1/dashboard/anomalies?limit=20` | Recent anomalies |
| `GET` | `/api/v1/alerts?status=OPEN` | SLA breaches |

Ingestion results:

```json
{ "eventId": "...", "result": "STORED" }
```

```json
{ "eventId": "...", "result": "DUPLICATE" }
```

```json
{
  "result": "REJECTED",
  "code": "MISSING_PAYLOAD_STATUS",
  "message": "Settlement payload does not contain STATUS"
}
```

## 11. Adapter CSV Import

Use one command-line script instead of a watcher service:

```powershell
python -m adapter.main data/events/booking.csv
python -m adapter.main data/events/settlement.csv
python -m adapter.main data/events/confirmation.csv
```

Then test special scenarios:

```powershell
python -m adapter.main data/scenarios/duplicates.csv
python -m adapter.main data/scenarios/missing_data.csv
python -m adapter.main data/scenarios/chaos.csv
```

The script should print:

```text
File: duplicates.csv
Rows read: 60
Stored: 30
Duplicates: 30
Rejected: 0
```

The adapter calls the FastAPI ingestion endpoint. This proves the same HTTP flow a future directory watcher will use.

The adapter must not import backend database code. Its only integration with the platform is the HTTP API.

## 12. Angular Screens

Phase 1 needs only three routes.

### `/dashboard`

- Total trade revisions.
- Completed.
- Failed.
- Waiting/in progress.
- Rejected events.
- Open SLA breaches.
- Recent failures.
- Recent anomalies.

### `/trades`

- Trade ID input.
- Optional version input.
- Search button.
- Matching versions.

### `/trades/:tradeId/:version`

- Booking -> Settlement -> Confirmation stepper.
- Current lifecycle status.
- Timestamp and status for every received step.
- Chronological event table.
- Raw payload viewer.
- Failure or anomaly explanation.
- Completed-hop SLA result.

The UI refreshes when the user searches or presses Refresh. Live updates come in Phase 2.

## 13. Running Phase 1

### Backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python backend/scripts/init_db.py
uvicorn backend.app.main:app --reload --port 8000
```

Backend URLs:

```text
API:     http://localhost:8000
Swagger: http://localhost:8000/docs
```

### Frontend

```powershell
cd frontend
npm install
npm start
```

Frontend URL:

```text
http://localhost:4200
```

## 14. Tests Required in Phase 1

- Valid event is stored.
- Invalid event is rejected.
- Duplicate event ID creates only one row.
- Version `5` becomes `005`.
- Timeline sorts by source timestamp.
- Booking failure makes the trade failed.
- Settlement failure prevents Confirmation expectation.
- Confirmation success completes the trade.
- Chaos data produces a lifecycle anomaly.
- A completed hop over its threshold creates one SLA alert.
- The same hop does not create a second alert.
- Dashboard totals match database state.

Run tests with:

```powershell
pytest
```

## 15. Phase 1 Build Order

1. Create the clean backend, adapter, SLA, and frontend folders.
2. Add SQLite and the four SQLAlchemy models.
3. Add Pydantic event validation.
4. Implement event ingestion and duplicate handling.
5. Implement lifecycle-state calculation.
6. Implement the SLA evaluator for completed hops.
7. Implement the CSV adapter.
8. Import the three baseline files.
9. Implement search, timeline, and alert APIs.
10. Build the Angular trade-search and trade-detail pages.
11. Add the dashboard.
12. Test duplicate, missing-data, chaos, and SLA cases.
13. Write the README demo commands.

## 16. Phase 1 Acceptance Checklist

- No Java, Supabase, Docker, or external service is required.
- Backend, adapter, and SLA code are Python.
- One command initializes the SQLite database.
- The importer loads the supplied CSV files.
- Duplicate event IDs are ignored.
- Invalid source payloads receive clear rejection reasons.
- Completed-hop SLA breaches are stored once and displayed.
- Search returns a chronologically ordered timeline.
- `TRD_1001`, version `750`, shows a Settlement failure.
- `TRD_1355`, version `317`, shows a lifecycle regression after chaos import.
- The Angular lifecycle tracker and dashboard work.
- FastAPI `/docs` lists every endpoint.
- pytest covers the core processing logic.

## 17. Later Phases

### Phase 2

- Upgrade the adapter command into a Python directory watcher.
- Add SSE live updates.
- Add a five-second SLA scheduler for missing-next-event breaches.
- Add topology configuration to the database.
- Add XML, DAT, and JSON parsers.

### Phase 3

- Replace SQLite with PostgreSQL.
- Add Alembic migrations.
- Add RabbitMQ if the judging requirements demand it.
- Add retry and dead-letter queues.
- Add multiple Python consumer workers.
- Add Docker Compose for repeatable deployment.
- Run and document load tests.
