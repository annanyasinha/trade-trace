# Trade Trace Technical Blueprint

> **Status: Archived reference only.** It contains an earlier Java-based design and must not be used for implementation. Use [MVP_TECHNICAL_BLUEPRINT.md](./MVP_TECHNICAL_BLUEPRINT.md) for the current Python-only backend and adapter plan.

## 1. Purpose

This document is the implementation contract for the Trade Trace hackathon project. It defines the selected technology stack, repository structure, runtime architecture, database schema, message contracts, APIs, validation rules, testing strategy, and recommended build sequence.

The target is a strong Intermediate implementation with selected Elite capabilities:

- Configurable file-based ingestion with XML, DAT, JSON, and supplied CSV support.
- RabbitMQ-based event delivery with durable queues and a dead-letter queue.
- Idempotent storage and chronological trade timelines.
- Dynamic topology and per-hop SLA configuration.
- Real-time UI updates through Server-Sent Events (SSE).
- Failure, duplicate, malformed-data, SLA, and lifecycle-regression detection.
- Restart-safe processing using broker acknowledgement after database commit.

## 2. Key Architecture Decisions

1. Use a monorepo so the whole solution can be started and demonstrated from one checkout.
2. Use one modular Spring Boot backend for the hackathon. Ingestion, trade tracking, topology, SLA, alerts, and SSE are separate code modules, not separate deployments.
3. Run the file adapter as a separate process because it represents software deployed beside a legacy application.
4. Use RabbitMQ for at-least-once delivery. The consumer acknowledges a message only after a successful database commit.
5. Use PostgreSQL as the system of record and JSONB for unstructured source metadata.
6. Treat `(tradeId, version)` as the identity of a trade revision. Normalize every version to a three-character string such as `005` or `750`.
7. Preserve both source event time and ingestion time. Source time controls the displayed timeline; ingestion time proves late or out-of-order arrival.
8. Use topology edges to store SLA values. SLA belongs to a source-to-target hop, not to a node.
9. Keep accepted events immutable. Build the current trade status as a projection that can be rebuilt from the event history.
10. Use an injectable clock. The supplied data is dated 2026-10-12, so demos and automated SLA tests must not depend directly on the machine clock.

## 3. Technology Stack

Use stable versions that support the versions already installed on the development machines. Pin exact patch versions in the build files and lockfiles when the repository is initialized.

| Area | Technology | Purpose |
|---|---|---|
| Frontend | Angular, TypeScript, Angular Material, RxJS | Dashboard, trade tracker, alerts, and administration UI |
| Topology visualization | Cytoscape.js or a simple SVG renderer | Display the runtime system graph without requiring a heavy diagramming platform |
| Backend | Java 21 LTS, Spring Boot, Maven | REST, message consumption, business logic, SLA jobs, and SSE |
| Persistence | Spring Data JPA plus targeted JDBC queries | CRUD and efficient timeline/dashboard queries |
| Database | PostgreSQL | Events, projections, topology, configuration, alerts, and audit data |
| Schema migration | Flyway | Versioned, repeatable database setup |
| Messaging | RabbitMQ | Durable event exchange, consumer queue, routing, retry, and DLQ |
| API documentation | OpenAPI 3 with springdoc | Interactive Swagger documentation and contract generation |
| Backend validation | Jakarta Bean Validation and JSON Schema | Envelope and canonical event validation |
| Backend testing | JUnit 5, Mockito, Spring Boot Test, Testcontainers | Unit and real integration testing with PostgreSQL and RabbitMQ |
| Frontend testing | Angular TestBed, Vitest or Karma, Playwright | Component and end-to-end browser tests |
| Load testing | k6 | Throughput and latency scenarios |
| Local runtime | Docker Compose | One-command local environment |
| Logging | SLF4J/Logback with JSON output and correlation IDs | Structured operational logs |
| Metrics | Spring Boot Actuator and Micrometer | Health, latency, consumer, queue, and business metrics |
| CI | GitHub Actions or the hackathon-provided CI runner | Build, test, lint, and container checks |

### Deliberately excluded from the first build

- Kubernetes.
- Production OAuth/OIDC infrastructure.
- Elasticsearch.
- Redis unless load testing proves the in-memory reorder buffer insufficient.
- A separate deployment for every backend module.
- Production disaster recovery or multi-region architecture.

## 4. Runtime Architecture

```text
Legacy-style files
  XML / DAT / JSON / supplied CSV
             |
             v
     File Adapter service
       - watches directories
       - parses source format
       - creates canonical event
       - publishes to RabbitMQ
             |
             v
  RabbitMQ exchange: trade.events
             |
             v
  Queue: trade.events.consumer.q
             |
             v
     Trade Trace backend
       - schema validation
       - 5-second reorder buffer
       - idempotent database insert
       - topology validation
       - trade-state projection
       - SLA evaluation
       - SSE publication
             |
             v
         PostgreSQL
             |
             v
        Angular web UI
```

Both the adapter and `POST /api/v1/trade-events` publish the same canonical message to RabbitMQ. This keeps file ingestion and HTTP ingestion behavior identical.

## 5. Repository and Folder Structure

```text
Trade Trace/
├── README.md
├── TECHNICAL_BLUEPRINT.md
├── pom.xml                         # Optional Maven aggregator for backend + adapter
├── compose.yaml                    # Full local stack
├── .env.example
├── .gitignore
├── .editorconfig
│
├── backend/
│   ├── pom.xml
│   ├── Dockerfile
│   ├── src/
│   │   ├── main/
│   │   │   ├── java/com/bnpparibas/tradetrace/
│   │   │   │   ├── TradeTraceApplication.java
│   │   │   │   ├── common/
│   │   │   │   │   ├── api/              # Error response and pagination models
│   │   │   │   │   ├── clock/            # SystemClock and DemoClock
│   │   │   │   │   ├── exception/        # Global exception handling
│   │   │   │   │   ├── logging/          # Correlation ID and structured logging
│   │   │   │   │   └── security/         # API-key filter
│   │   │   │   ├── ingestion/
│   │   │   │   │   ├── api/              # POST trade event controller
│   │   │   │   │   ├── contract/         # Canonical event DTOs
│   │   │   │   │   ├── messaging/        # Rabbit publisher and consumer
│   │   │   │   │   ├── reorder/          # Five-second event-time buffer
│   │   │   │   │   ├── validation/       # Schema and semantic validation
│   │   │   │   │   └── rejection/        # DLQ and rejected-event handling
│   │   │   │   ├── trade/
│   │   │   │   │   ├── api/              # Search, timeline, and version endpoints
│   │   │   │   │   ├── domain/           # Trade event and lifecycle rules
│   │   │   │   │   ├── persistence/      # Entities and repositories
│   │   │   │   │   ├── projection/       # Current-state projection
│   │   │   │   │   └── service/
│   │   │   │   ├── topology/
│   │   │   │   │   ├── api/              # Node and edge CRUD
│   │   │   │   │   ├── domain/           # Cycle and transition validation
│   │   │   │   │   ├── persistence/
│   │   │   │   │   └── service/
│   │   │   │   ├── sla/
│   │   │   │   │   ├── api/              # Alert query and acknowledgement
│   │   │   │   │   ├── engine/           # Scheduled SLA evaluation
│   │   │   │   │   ├── persistence/
│   │   │   │   │   └── service/
│   │   │   │   ├── dashboard/
│   │   │   │   │   ├── api/
│   │   │   │   │   └── service/
│   │   │   │   ├── streaming/
│   │   │   │   │   ├── api/              # SSE endpoint
│   │   │   │   │   ├── hub/              # Subscriber registry
│   │   │   │   │   └── model/
│   │   │   │   ├── adapterconfig/
│   │   │   │   │   ├── api/
│   │   │   │   │   ├── persistence/
│   │   │   │   │   └── service/
│   │   │   │   └── config/
│   │   │   │       ├── DatabaseConfig.java
│   │   │   │       ├── RabbitConfig.java
│   │   │   │       ├── SseConfig.java
│   │   │   │       └── OpenApiConfig.java
│   │   │   └── resources/
│   │   │       ├── application.yml
│   │   │       ├── application-local.yml
│   │   │       ├── application-test.yml
│   │   │       └── db/migration/
│   │   │           ├── V001__create_topology.sql
│   │   │           ├── V002__create_trade_events.sql
│   │   │           ├── V003__create_trade_state.sql
│   │   │           ├── V004__create_sla_alerts.sql
│   │   │           ├── V005__create_adapter_config.sql
│   │   │           ├── V006__create_rejections_and_consumer_state.sql
│   │   │           └── V007__seed_hackathon_topology.sql
│   │   └── test/
│   │       ├── java/com/bnpparibas/tradetrace/
│   │       │   ├── unit/
│   │       │   ├── integration/
│   │       │   └── contract/
│   │       └── resources/
│   └── target/                     # Generated; ignored by Git
│
├── adapter/
│   ├── pom.xml
│   ├── Dockerfile
│   ├── src/
│   │   ├── main/
│   │   │   ├── java/com/bnpparibas/tradetrace/adapter/
│   │   │   │   ├── AdapterApplication.java
│   │   │   │   ├── config/                # Adapter configuration loading
│   │   │   │   ├── health/                # GET /health
│   │   │   │   ├── watcher/               # Stable-file detection and archive handling
│   │   │   │   ├── parser/
│   │   │   │   │   ├── SourceParser.java
│   │   │   │   │   ├── BookingXmlParser.java
│   │   │   │   │   ├── SettlementDatParser.java
│   │   │   │   │   ├── ConfirmationJsonParser.java
│   │   │   │   │   └── SuppliedCsvParser.java
│   │   │   │   ├── mapping/               # Source payload to canonical event
│   │   │   │   ├── publisher/             # RabbitMQ and optional HTTP publisher
│   │   │   │   └── idempotency/           # Deterministic event ID fallback
│   │   │   └── resources/
│   │   │       ├── application.yml
│   │   │       └── adapter-config.example.yml
│   │   └── test/
│   │       ├── java/
│   │       └── resources/fixtures/
│   └── target/                     # Generated; ignored by Git
│
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── angular.json
│   ├── tsconfig.json
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── public/
│   └── src/
│       ├── main.ts
│       ├── styles.scss
│       ├── environments/
│       │   ├── environment.ts
│       │   └── environment.production.ts
│       └── app/
│           ├── app.component.ts
│           ├── app.config.ts
│           ├── app.routes.ts
│           ├── core/
│           │   ├── api/                    # Generated or handwritten API clients
│           │   ├── auth/                   # API-key interceptor
│           │   ├── models/
│           │   ├── services/               # SSE, notifications, clock
│           │   └── layout/
│           ├── shared/
│           │   ├── components/
│           │   │   ├── lifecycle-stepper/
│           │   │   ├── status-chip/
│           │   │   ├── sla-badge/
│           │   │   ├── empty-state/
│           │   │   └── payload-viewer/
│           │   ├── pipes/
│           │   └── utils/
│           └── features/
│               ├── dashboard/
│               ├── trade-search/
│               ├── trade-detail/
│               ├── alerts/
│               ├── topology-admin/
│               ├── adapter-config/
│               └── rejected-events/
│
├── contracts/
│   ├── openapi/trade-trace-api.yaml
│   ├── asyncapi/trade-events.yaml
│   ├── json-schema/trade-event.schema.json
│   ├── json-schema/topology-node.schema.json
│   ├── json-schema/topology-edge.schema.json
│   └── examples/
│       ├── trade-event.json
│       ├── failed-trade-event.json
│       ├── topology.json
│       └── sse-events.txt
│
├── infra/
│   ├── postgres/
│   │   └── README.md               # Flyway owns schema; no duplicate SQL here
│   ├── rabbitmq/
│   │   ├── definitions.json
│   │   └── rabbitmq.conf
│   ├── nginx/
│   │   └── default.conf
│   └── monitoring/
│       └── prometheus.yml           # Optional during the hackathon
│
├── tools/
│   ├── demo-loader/
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── load-baseline.ts
│   │       ├── load-duplicates.ts
│   │       ├── load-chaos.ts
│   │       ├── load-missing-data.ts
│   │       └── generate-out-of-order.ts
│   └── load-tests/
│       ├── smoke.js
│       ├── sustained-1000-per-minute.js
│       └── burst-test.js
│
├── scripts/
│   ├── dev-up.ps1
│   ├── dev-down.ps1
│   ├── test-all.ps1
│   ├── run-demo.ps1
│   └── reset-demo-data.ps1
│
├── docs/
│   ├── architecture.md
│   ├── api-guide.md
│   ├── adapter-configuration.md
│   ├── demo-runbook.md
│   ├── performance-report.md
│   └── decisions/
│       ├── 001-modular-monolith.md
│       ├── 002-rabbitmq-delivery-semantics.md
│       └── 003-event-time-ordering.md
│
├── runtime-data/                    # Generated locally; ignored by Git
│   ├── booking/incoming/
│   ├── booking/processed/
│   ├── booking/error/
│   ├── settlement/incoming/
│   ├── settlement/processed/
│   ├── settlement/error/
│   ├── confirmation/incoming/
│   ├── confirmation/processed/
│   └── confirmation/error/
│
├── data/                            # Supplied hackathon data; keep unchanged
│   ├── trade-trace-onboarding.csv
│   ├── booking.csv
│   ├── settlement.csv
│   ├── confirmation.csv
│   ├── duplicates.csv
│   ├── missing_data.csv
│   └── chaos.csv
│
└── .github/workflows/
    ├── backend.yml
    ├── frontend.yml
    └── integration.yml
```

## 6. Canonical Trade Event Contract

```json
{
  "eventId": "402d54a1-984f-4222-9177-d9f1d6f26f08",
  "tradeId": "TRD_1001",
  "version": "750",
  "occurredAt": "2026-10-12T14:03:18Z",
  "receivedAt": "2026-10-12T14:03:19Z",
  "sourceSystem": "SETTLEMENT",
  "eventStatus": "SETTLEMENT_FAILED",
  "metadata": {
    "user": "SYS_07",
    "errorCode": "SETTLE_001",
    "errorMessage": "Settlement rejected"
  },
  "source": {
    "adapterId": "settlement-adapter-01",
    "fileName": "SETTLE_1001.dat",
    "contentType": "text/plain"
  }
}
```

### Required validation

- `eventId`: valid UUID.
- `tradeId`: nonblank, maximum 100 characters.
- `version`: exactly three digits matching `^[0-9]{3}$`.
- `occurredAt`: valid UTC ISO-8601 timestamp.
- `receivedAt`: assigned by the platform if absent.
- `sourceSystem`: must match an active topology node.
- `eventStatus`: nonblank and maximum 100 characters.
- `metadata`: JSON object; may be empty.

### Input normalization

- Accept `version`, `versionNumber`, integer versions, and numeric strings at the adapter boundary.
- Convert all versions to a zero-padded string.
- Accept `eventId` and `eventid` at the adapter boundary; publish only `eventId`.
- Normalize system names to uppercase.
- Preserve the original raw content for rejected events.
- Validate payload fields as well as the outer CSV columns. The supplied missing-data file has valid outer columns but intentionally incomplete inner payloads.

## 7. RabbitMQ Design

### Exchanges and queues

| Name | Type | Use |
|---|---|---|
| `trade.events` | Topic exchange, durable | Accepted canonical trade events |
| `trade.events.consumer.q` | Durable quorum queue | Main backend consumer |
| `trade.events.retry` | Topic exchange, durable | Controlled retry routing |
| `trade.events.retry.q` | Durable queue with TTL | Temporary failures before redelivery |
| `trade.events.dlx` | Topic exchange, durable | Invalid or permanently failed events |
| `trade.events.dlq` | Durable quorum queue | Dead-letter storage and operator review |

### Routing keys

- `node.booking`
- `node.settlement`
- `node.confirmation`
- `node.<normalized-system-name>` for dynamically added nodes.
- `invalid.schema`
- `invalid.semantic`
- `processing.failed`

### Delivery behavior

1. Publisher confirms must be enabled.
2. The consumer uses manual acknowledgement.
3. A message is acknowledged only after event insert and projection update commit.
4. Database uniqueness makes redelivery safe.
5. Non-retryable validation failures go to the DLQ and `rejected_event` table.
6. Retryable database/network failures use bounded retry before DLQ.
7. RabbitMQ delivery tags are channel-scoped. Store them for diagnostics if required by the challenge, but use durable queues and broker redelivery for real restart recovery.

## 8. PostgreSQL Schema

The following is the target logical schema. Implement it through the Flyway files listed in the folder structure.

```sql
CREATE TABLE topology_node (
    id                  UUID PRIMARY KEY,
    system_name         VARCHAR(100) NOT NULL UNIQUE,
    display_name        VARCHAR(150) NOT NULL,
    display_order       INTEGER NOT NULL DEFAULT 0,
    terminal_node       BOOLEAN NOT NULL DEFAULT FALSE,
    active              BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    version_no          BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE topology_edge (
    id                    UUID PRIMARY KEY,
    from_node_id          UUID NOT NULL REFERENCES topology_node(id),
    to_node_id            UUID NOT NULL REFERENCES topology_node(id),
    expected_sla_seconds  INTEGER NOT NULL CHECK (expected_sla_seconds > 0),
    active                BOOLEAN NOT NULL DEFAULT TRUE,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (from_node_id, to_node_id),
    CHECK (from_node_id <> to_node_id)
);

CREATE TABLE adapter_config (
    id                  UUID PRIMARY KEY,
    system_name         VARCHAR(100) NOT NULL REFERENCES topology_node(system_name),
    ingestion_method    VARCHAR(30) NOT NULL,
    hostname            VARCHAR(255),
    directory_path      VARCHAR(1000),
    file_pattern        VARCHAR(255),
    parser_type         VARCHAR(30) NOT NULL,
    connection_details  JSONB NOT NULL DEFAULT '{}'::jsonb,
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (system_name)
);

CREATE TABLE trade_event (
    trade_id             VARCHAR(100) NOT NULL,
    version              CHAR(3) NOT NULL CHECK (version ~ '^[0-9]{3}$'),
    event_id             UUID NOT NULL,
    source_system        VARCHAR(100) NOT NULL REFERENCES topology_node(system_name),
    event_status         VARCHAR(100) NOT NULL,
    occurred_at          TIMESTAMPTZ NOT NULL,
    received_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    sequence_number      BIGINT,
    metadata             JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_details       JSONB NOT NULL DEFAULT '{}'::jsonb,
    anomaly_type         VARCHAR(50),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (trade_id, version, event_id),
    UNIQUE (event_id)
);

CREATE INDEX idx_trade_event_timeline
    ON trade_event (trade_id, version, occurred_at, received_at);

CREATE INDEX idx_trade_event_source_time
    ON trade_event (source_system, occurred_at DESC);

CREATE INDEX idx_trade_event_status
    ON trade_event (event_status);

CREATE INDEX idx_trade_event_metadata_gin
    ON trade_event USING GIN (metadata);

CREATE TABLE trade_current_state (
    trade_id             VARCHAR(100) NOT NULL,
    version              CHAR(3) NOT NULL,
    current_node         VARCHAR(100),
    current_status       VARCHAR(100),
    lifecycle_status     VARCHAR(30) NOT NULL,
    progress_percent     NUMERIC(5,2) NOT NULL DEFAULT 0,
    latest_occurred_at   TIMESTAMPTZ,
    latest_received_at   TIMESTAMPTZ,
    expected_next_node   VARCHAR(100),
    has_sla_breach       BOOLEAN NOT NULL DEFAULT FALSE,
    has_anomaly          BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (trade_id, version)
);

CREATE INDEX idx_trade_state_dashboard
    ON trade_current_state (lifecycle_status, has_sla_breach, updated_at DESC);

CREATE TABLE sla_alert (
    id                    UUID PRIMARY KEY,
    trade_id              VARCHAR(100) NOT NULL,
    version               CHAR(3) NOT NULL,
    from_system           VARCHAR(100) NOT NULL,
    expected_to_system    VARCHAR(100) NOT NULL,
    expected_sla_seconds  INTEGER NOT NULL,
    elapsed_seconds       BIGINT NOT NULL,
    status                VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    breached_at           TIMESTAMPTZ NOT NULL,
    acknowledged_at       TIMESTAMPTZ,
    acknowledged_by       VARCHAR(100),
    resolved_at           TIMESTAMPTZ,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (trade_id, version, from_system, expected_to_system, status)
);

CREATE INDEX idx_sla_alert_open
    ON sla_alert (status, breached_at DESC);

CREATE TABLE rejected_event (
    id                  UUID PRIMARY KEY,
    event_id            UUID,
    trade_id            VARCHAR(100),
    version             VARCHAR(20),
    source_system       VARCHAR(100),
    reason_code         VARCHAR(50) NOT NULL,
    reason_message      TEXT NOT NULL,
    raw_payload         JSONB,
    raw_content         TEXT,
    status              VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    received_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    replayed_at         TIMESTAMPTZ
);

CREATE INDEX idx_rejected_event_open
    ON rejected_event (status, received_at DESC);

CREATE TABLE consumer_state (
    consumer_group      VARCHAR(100) PRIMARY KEY,
    consumer_instance  VARCHAR(100),
    last_event_id       UUID,
    last_delivery_tag   BIGINT,
    last_processed_at   TIMESTAMPTZ,
    processed_count     BIGINT NOT NULL DEFAULT 0,
    metadata            JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE configuration_audit (
    id                  UUID PRIMARY KEY,
    entity_type         VARCHAR(50) NOT NULL,
    entity_id           VARCHAR(100) NOT NULL,
    action              VARCHAR(20) NOT NULL,
    changed_by          VARCHAR(100) NOT NULL,
    changed_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    before_value        JSONB,
    after_value         JSONB
);
```

### Lifecycle status values

- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`
- `WAITING`
- `REJECTED`

### Anomaly values

- `OUT_OF_ORDER_ARRIVAL`
- `UNEXPECTED_TRANSITION`
- `STAGE_REGRESSION`
- `REPEATED_STAGE`
- `UNKNOWN_SOURCE_SYSTEM`
- `PAYLOAD_MISMATCH`
- `MISSING_REQUIRED_DATA`

## 9. REST API

All business endpoints use `/api/v1`. Swagger is available at `/swagger-ui.html`, and the generated OpenAPI document is available at `/v3/api-docs`.

### 9.1 Health and ingestion

| Method | Path | Purpose | Success |
|---|---|---|---|
| `GET` | `/actuator/health` | Backend, database, and RabbitMQ health | `200` |
| `GET` | Adapter `/health` | Watcher active and target reachable | `200` |
| `POST` | `/api/v1/trade-events` | Validate and publish one canonical event | `202` |
| `POST` | `/api/v1/trade-events/batch` | Demo/test batch publishing with a safe size limit | `202` |

`POST /api/v1/trade-events` request uses the canonical event contract. Example response:

```json
{
  "eventId": "402d54a1-984f-4222-9177-d9f1d6f26f08",
  "status": "ACCEPTED",
  "correlationId": "corr-7b05e4c8"
}
```

Use `400` for malformed JSON, `422` for semantic validation failures, `401` for a missing or invalid API key, and `503` when the broker is unavailable.

### 9.2 Trade search and timeline

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/trades?tradeId={id}&version={version}` | Search for a specific trade revision |
| `GET` | `/api/v1/trades/{tradeId}/versions` | List available versions |
| `GET` | `/api/v1/trades/{tradeId}/versions/{version}` | Current state and summary |
| `GET` | `/api/v1/trades/{tradeId}/versions/{version}/timeline` | Events ordered by `occurredAt` |
| `GET` | `/api/v1/trades/{tradeId}/versions/{version}/alerts` | Alerts for one trade revision |

Trade detail response:

```json
{
  "tradeId": "TRD_1001",
  "version": "750",
  "lifecycleStatus": "FAILED",
  "currentNode": "SETTLEMENT",
  "currentStatus": "SETTLEMENT_FAILED",
  "expectedNextNode": null,
  "progressPercent": 66.67,
  "hasSlaBreach": true,
  "hasAnomaly": false,
  "timeline": []
}
```

### 9.3 Dashboard

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/dashboard/summary` | KPI counts and processing totals |
| `GET` | `/api/v1/dashboard/failures?limit=20` | Recent failed trades |
| `GET` | `/api/v1/dashboard/sla-breaches?limit=20` | Recent open SLA breaches |
| `GET` | `/api/v1/dashboard/anomalies?limit=20` | Sequence and validation anomalies |
| `GET` | `/api/v1/dashboard/throughput?window=15m` | Ingestion rate and latency buckets |

Summary fields should include received, accepted, stored, duplicate, rejected, in-progress, completed, failed, breached, and anomalous counts.

### 9.4 Topology administration

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/topology` | Complete graph with nodes and edges |
| `POST` | `/api/v1/topology/nodes` | Create a node |
| `PUT` | `/api/v1/topology/nodes/{id}` | Update a node |
| `DELETE` | `/api/v1/topology/nodes/{id}` | Deactivate a node |
| `POST` | `/api/v1/topology/edges` | Create a directed edge and SLA |
| `PUT` | `/api/v1/topology/edges/{id}` | Change endpoints or SLA |
| `DELETE` | `/api/v1/topology/edges/{id}` | Deactivate an edge |
| `POST` | `/api/v1/topology/validate` | Validate cycles, duplicates, and disconnected nodes |

Changes must take effect without restarting the backend. Publish a `topology-changed` SSE event after commit.

### 9.5 Adapter configuration

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/adapter-configs` | List configurations |
| `GET` | `/api/v1/adapter-configs/{systemName}` | Read one configuration |
| `POST` | `/api/v1/adapter-configs` | Create configuration |
| `PUT` | `/api/v1/adapter-configs/{systemName}` | Update configuration |
| `DELETE` | `/api/v1/adapter-configs/{systemName}` | Disable configuration |

Supported methods initially:

- `FILE_WATCH`
- `DB_POLL` as a post-MVP extension.
- `MESSAGE_STREAM` as a post-MVP extension.

### 9.6 Alerts and rejected events

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/alerts?status=OPEN` | Paginated alerts |
| `POST` | `/api/v1/alerts/{id}/acknowledge` | Record operator acknowledgement |
| `GET` | `/api/v1/rejected-events?status=OPEN` | Paginated rejected events |
| `GET` | `/api/v1/rejected-events/{id}` | Raw content and rejection details |
| `POST` | `/api/v1/rejected-events/{id}/replay` | Replay after correction; stretch goal |

### 9.7 SSE

```http
GET /api/v1/stream?topics=node.BOOKING,node.SETTLEMENT,node.CONFIRMATION,alert,topology
Accept: text/event-stream
X-API-Key: <demo-api-key>
```

SSE event names:

- `trade-event`
- `trade-state-changed`
- `sla-alert`
- `topology-changed`
- `rejected-event`
- `heartbeat`

Every SSE data object includes `eventId`, `eventType`, `publishedAt`, and `correlationId`.

## 10. File Adapter Behavior

1. Read adapter configuration at startup.
2. Watch only the configured directory and file pattern.
3. Wait until file size and modification time are stable before parsing.
4. Select parser using `parserType` or source-system mapping.
5. Validate source-specific required fields.
6. Convert the source record to the canonical event.
7. Preserve an incoming event ID. If none exists, generate a deterministic UUID from source system, stable file identity, record index, and content hash.
8. Publish with the routing key `node.<lowercase-system-name>`.
9. Move successfully published files to `processed/`.
10. Move permanently invalid files to `error/` and write a structured error log.

The supplied CSV files are handled by `SuppliedCsvParser`. For the visual demo, the demo loader can also extract the payload column into XML, DAT, and JSON files placed in their system-specific incoming directories.

## 11. Ordering and Trade-State Rules

### Five-second reorder window

1. Group received messages by `(tradeId, version)`.
2. Hold them for up to five seconds from the first buffered message.
3. Sort within the group by `occurredAt`, then `receivedAt`, then `eventId`.
4. Insert and project them in that order in one transaction where practical.
5. Acknowledge RabbitMQ messages only after commit.
6. Timeline queries always include an explicit `ORDER BY occurred_at, received_at, event_id` as a final guarantee.

### State projection

- A failure status makes the trade `FAILED` at that node.
- Reaching a terminal topology node successfully makes the trade `COMPLETED`.
- A successful nonterminal node makes the trade `WAITING` for its configured downstream node.
- A source node that is not a valid downstream transition creates an anomaly.
- A later event with an earlier source timestamp is valid in the timeline but marked `OUT_OF_ORDER_ARRIVAL`.
- A later event that moves backward in the topology is marked `STAGE_REGRESSION`.

Progress is calculated from the longest valid path reached, not merely the number of stored events.

## 12. SLA Engine

Run every five seconds using the injected application clock.

For each active trade revision:

1. Read the latest valid lifecycle event.
2. Find the expected downstream topology edge.
3. If the downstream event exists, compare the two source timestamps.
4. If the downstream event does not exist, compare the application clock with the latest source timestamp.
5. Create one open alert when elapsed time exceeds the edge SLA.
6. Publish the alert to SSE topic `alert`.
7. Resolve the open alert when the expected downstream event later arrives, while preserving alert history.

Use a demo-clock setting such as `TRADE_TRACE_CLOCK_MODE=DATASET` with a controllable `TRADE_TRACE_DEMO_NOW`. Production mode uses UTC system time.

## 13. Configuration and Environment Variables

```dotenv
POSTGRES_DB=trade_trace
POSTGRES_USER=trade_trace
POSTGRES_PASSWORD=trade_trace_local
POSTGRES_PORT=5432

RABBITMQ_HOST=rabbitmq
RABBITMQ_PORT=5672
RABBITMQ_USER=trade_trace
RABBITMQ_PASSWORD=trade_trace_local
RABBITMQ_MANAGEMENT_PORT=15672

BACKEND_PORT=8080
FRONTEND_PORT=4200
ADAPTER_PORT=8081
TRADE_TRACE_API_KEY=hackathon-demo-key
TRADE_TRACE_REORDER_WINDOW_MS=5000
TRADE_TRACE_CLOCK_MODE=SYSTEM
TRADE_TRACE_DEMO_NOW=2026-10-12T14:15:00Z

ADAPTER_SYSTEM_NAME=BOOKING
ADAPTER_METHOD=FILE_WATCH
ADAPTER_DIRECTORY=/runtime-data/booking/incoming
ADAPTER_FILE_PATTERN=*.xml
ADAPTER_PARSER_TYPE=BOOKING_XML
```

Never commit real credentials. `.env.example` contains only local demonstration values.

## 14. Docker Compose Services and Ports

| Service | Internal purpose | Host port |
|---|---|---:|
| `postgres` | Database | `5432` |
| `rabbitmq` | AMQP broker | `5672` |
| `rabbitmq` | Management UI | `15672` |
| `backend` | REST, SLA, consumer, SSE | `8080` |
| `adapter-booking` | Booking watcher health | `8081` |
| `adapter-settlement` | Settlement watcher health | `8082` |
| `adapter-confirmation` | Confirmation watcher health | `8083` |
| `frontend` | Angular UI | `4200` in development, `80` in packaged demo |

The three adapter containers use the same image with different configuration and mounted directories.

## 15. Testing Plan

### Unit tests

- XML, DAT, JSON, and CSV parsing.
- Version normalization.
- Deterministic event-ID fallback.
- Topology cycle detection.
- Valid and invalid state transitions.
- SLA boundary behavior.
- Reorder-buffer sorting.
- Current-state projection.

### Integration tests

- Publish message, store event, update projection, and receive SSE notification.
- Duplicate event ID creates only one database row.
- Invalid event reaches DLQ and `rejected_event`.
- Consumer is killed before acknowledgement and safely redelivers after restart.
- Dynamic topology change affects the next processed event without restart.
- SLA breach produces one database alert and one SSE alert.
- Late downstream event resolves the open SLA alert.

### Required dataset assertions

- Baseline files contain 1,000 Booking, 893 Settlement, and 797 Confirmation events.
- Duplicate file contains 60 records but only 30 unique event IDs.
- Missing-data file produces explicit source-payload validation failures.
- Chaos file produces lifecycle regression/anomaly flags on existing trades.
- Add a generated fixture where per-trade arrival order is reversed but source timestamps are correct.

### Performance tests

1. Smoke: 100 events.
2. Intermediate target: at least 1,000 events per minute for 10 minutes.
3. MVP file target: at least 500 files per minute.
4. Stretch burst: increase toward 10,000 events per second and report the measured limit honestly.
5. Measure p50, p95, and p99 ingestion-to-SSE latency, database insert rate, queue depth, failures, CPU, and memory.

## 16. UI Pages and Routes

| Route | Page |
|---|---|
| `/dashboard` | KPIs, recent failures, SLA alerts, anomalies, and throughput |
| `/trades` | Trade ID/version search |
| `/trades/:tradeId/:version` | Visual lifecycle, ordered events, alerts, and raw metadata |
| `/alerts` | Open and historical SLA alerts |
| `/admin/topology` | Node and edge management with SLA editing |
| `/admin/adapters` | Adapter configuration |
| `/operations/rejected-events` | Invalid event details and optional replay |

Status colors must be consistent:

- Green: completed or successful.
- Blue: active/in progress.
- Amber: waiting or SLA warning.
- Red: failed or SLA breached.
- Grey: not reached.
- Purple: anomaly such as stage regression.

Do not use color as the only indicator; always include text and an icon or shape.

## 17. Initial Seed Topology

```text
BOOKING --30 seconds--> SETTLEMENT --60 seconds--> CONFIRMATION
```

`CONFIRMATION` is a terminal node. The `120` value in the supplied Confirmation onboarding row should not create a nonexistent outgoing edge. Preserve it in import diagnostics if needed, but do not treat it as an active hop SLA.

Initial adapter mapping:

| System | Parser | Pattern |
|---|---|---|
| BOOKING | `BOOKING_XML` | `*.xml` |
| SETTLEMENT | `SETTLEMENT_DAT` | `SETTLE_*.dat` |
| CONFIRMATION | `CONFIRMATION_JSON` | `*.json` |

## 18. Recommended Build Order

1. Create root project files, Docker Compose, PostgreSQL, and RabbitMQ.
2. Add Flyway migrations and seed the three-node topology.
3. Implement the canonical event DTO and JSON Schema.
4. Implement REST publishing and RabbitMQ consumption.
5. Add idempotent event storage and timeline search.
6. Add trade-state projection and failure handling.
7. Implement the supplied CSV parser and baseline data loader.
8. Build the Angular dashboard and trade-detail lifecycle tracker.
9. Add SSE and live UI refresh.
10. Add topology CRUD, cycle validation, and immediate config refresh.
11. Add the SLA engine and alerts.
12. Add XML, DAT, and JSON directory watchers.
13. Add DLQ/rejected-event operations.
14. Implement duplicate, missing-data, chaos, and out-of-order tests.
15. Run load tests, capture evidence, and finalize the demo runbook.

## 19. Definition of Done for the Hackathon Submission

- `docker compose up` starts the complete platform.
- All supplied data scenarios can be run from a documented command.
- Operators can search by trade ID and version.
- The UI displays a chronologically ordered lifecycle.
- Failures and raw metadata are visible.
- Duplicate event IDs do not create duplicate rows.
- Invalid source payloads are quarantined with specific reasons.
- Unexpected transitions and stage regressions are visible.
- SLA values come from the live topology configuration.
- An SLA breach is stored and pushed to the UI within seconds.
- Topology changes take effect without restarting services.
- Consumer restart causes neither event loss nor duplicate state changes.
- Swagger, configuration guidance, architecture notes, and the demo runbook are included.
- Automated tests cover the critical end-to-end path.
