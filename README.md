# Data Engineering Platform

An end-to-end, multi-tenant data engineering platform for
synthetic wealth-management data, implementing a configurable
Medallion architecture, automated data quality enforcement,
and operational monitoring.

## Project Overview

The platform addresses three core engineering challenges:

| Component | Description |
|---|---|
| DATA-1 | YAML-driven Medallion Pipeline Engine |
| DATA-2 | Automated Data Quality Framework |
| DATA-3 | Data Lineage, Platform Health and Alerting |

## Architecture

```mermaid
flowchart TD
    A[Synthetic Data Generator] --> B[CSV Source Data]
    B --> C[ORC Conversion]
    C --> D[MinIO Object Storage]
    D --> E[Bronze - 10 External Tables]
    E --> F[Silver - 10 Normalized Tables]
    F --> G{Data Quality Gate}
    G -->|Pass| H[Gold - 3 Analytical Tables]
    G -->|Fail| I[Pipeline Failure]
    H --> J[Final Validation]

    K[Apache Airflow] -. Orchestration .-> F
    K -. Orchestration .-> H
    L[Health Collector] --> M[SQLite Monitoring Store]
    F -. Metrics .-> L
    M --> N[Health Console and Alerts]
    O[YAML and SQL Configurations] --> P[Lineage Parser]
    P --> Q[Dependency Graph and Validation]
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Pipeline execution, validation and monitoring |
| ClickHouse | Analytical database |
| MinIO | S3-compatible Bronze object storage |
| Apache ORC | Columnar storage format |
| Apache Airflow | Pipeline orchestration and scheduled monitoring |
| PostgreSQL | Airflow metadata database |
| SQLite | Persistent health metrics and alert history |
| YAML | Declarative pipeline and quality configuration |
| SQLGlot | SQL parsing for lineage and tenant validation |
| Docker Compose | Local infrastructure |
| GitHub Actions | Continuous integration |

## DATA-1: Medallion Pipeline Engine

### Bronze Layer

- 10 synthetic wealth-management datasets.
- 210 partitioned ORC files.
- Three independent organisations.
- Seven processing dates.
- S3-compatible external ClickHouse tables.
- Custom CLI for discovering ORC schemas and generating
  draft Bronze YAML configurations.

### Silver Layer

Ten normalized relational datasets:

| Table | Business entity |
|---|---|
| silver_clients | Clients |
| silver_accounts | Accounts |
| silver_portfolios | Investment portfolios |
| silver_securities | Financial securities |
| silver_holdings | Portfolio holdings |
| silver_transactions | Financial transactions |
| silver_trades | Securities trades |
| silver_advisors | Financial advisors |
| silver_fees | Account fees |
| silver_statements | Account statements |

Six SQL-driven transformations and four Python-driven
transformations are configured through YAML.

Transformations include:

- Schema normalization and type conversion.
- Required-field validation.
- Composite business-key deduplication.
- Organisation-level isolation.
- Processing-date isolation.
- Staging-table validation before publication.

Client history and current-state modeling are also included
as supplementary demonstrations.

### Gold Layer

Three YAML-configured analytical models:

| Table | Purpose |
|---|---|
| gold_account_activity | Consolidated account activity |
| gold_portfolio_holdings | Portfolio investment exposure |
| gold_statement_summary | Financial statement summaries |

Gold models use ClickHouse MergeTree tables for analytical
queries and predictable batch publication.

Automated SQL guards validate organisation-level grouping
and tenant-aware joins.

### Multi-Tenant Isolation

The synthetic dataset includes business identifiers shared
across organisations.

Deduplication uses organisation identifiers, business keys
and processing dates rather than business identifiers alone.

This prevents records belonging to different organisations
from being incorrectly merged.

### Bronze Schema Discovery

Inspect an ORC file and generate a draft YAML configuration:

```bash
make schema FILE=/path/to/sample.orc TABLE=clients
```

The CLI discovers column names, data types and nullability.

Storage paths and partition definitions follow the project's
configured conventions and require review before deployment.

## DATA-2: Automated Data Quality Framework

A reusable, configuration-driven data quality engine
separates validation logic from database access.

### Supported Checks

- Required-field and null validation.
- Composite-key uniqueness.
- Numeric range validation.
- Cross-tenant reference validation.
- Source-to-target row-count reconciliation.

Automatic guards are generated from Silver pipeline metadata.

Source reconciliation compares eligible, deduplicated
source-key counts with target row counts rather than relying
on fixed dataset sizes.

### Severity Handling

- ERROR: fails the quality gate and prevents downstream execution.
- WARNING: reports the anomaly without stopping execution.

### Corruption Demonstration

The integration demonstration creates an isolated database
and deliberately introduces:

1. A duplicate business key.
2. A missing organisation identifier.
3. An invalid tenant reference.

The framework detects each corruption and confirms that the
clean baseline is restored afterward.

The operational database is not modified by this demonstration.

```bash
make quality
make corruption
```

## DATA-3: Platform Health and Data Lineage

### Lineage Engine

The lineage engine parses SQL transformations and YAML
configuration bundles to construct a dependency graph.

The operational graph contains:

- 23 tables.
- 18 dependency edges.
- 10 Bronze tables.
- 10 Silver tables.
- 3 Gold tables.

Validation identifies:

- Missing table references.
- Duplicate declarations.
- Missing DAG associations.
- Unconsumed Silver outputs.
- Dependency cycles.
- Configuration parsing errors.

Synthetic broken configurations are included under
`tests/fixtures/lineage/`.

### Lineage Visualization

- [Operational lineage graph](docs/DATA-3-LINEAGE.md)
- [Lineage anomaly demonstration](docs/DATA-3-LINEAGE-VALIDATION.md)

```bash
make lineage
make lineage-check
```

### Health Monitoring

The primary monitoring scope covers all ten Silver tables.

Collected metrics include:

- Row counts.
- Storage footprints.
- Latest processing timestamps.
- Latest ingestion timestamps.
- Freshness age.

Monitoring history is stored in SQLite without collecting
raw business records.

The full 23-table dependency graph remains available
independently of the primary metric collection scope.

### Freshness Thresholds

| Tables | Warning | Critical |
|---|---:|---:|
| Transactions and trades | 12 hours | 24 hours |
| Clients and advisors | 48 hours | 72 hours |
| Other Silver tables | 24 hours | 48 hours |

These thresholds are illustrative schedules for the
synthetic platform.

### Alert Lifecycle

Alerts are tracked across monitoring executions.

The alerting engine supports:

- New incident detection.
- Deduplication of persistent incidents.
- Severity escalation.
- Incident resolution.
- Historical metric baselines.

### Health Console

The CLI displays three operational states:

- GREEN: healthy.
- YELLOW: warning.
- RED: critical anomaly.

```bash
make health
```

### Scheduled Monitoring

Airflow DAG: `platform_health_monitoring`

The DAG collects health metrics every hour and persists
monitoring history in the Airflow logs volume.

Operational guidance is available in the
[monitoring runbook](docs/DATA-3-RUNBOOK.md).

## Airflow Orchestration

### Main Pipeline

DAG ID: `wealth_management_silver_gold`

```mermaid
flowchart LR
    A[Silver SQL] --> B[Silver Python]
    B --> C[Silver Quality Gate]
    C --> D[Gold Pipeline]
    D --> E[Final Quality Validation]
```

The main pipeline runs on demand and prevents overlapping
runs of the same DAG.

### Monitoring Pipeline

DAG ID: `platform_health_monitoring`

Schedule: hourly.

The monitoring pipeline operates independently of the main
transformation pipeline.

## Local Setup

### Prerequisites

- Docker and Docker Compose.
- Python 3.12.
- Git.
- Make.

### Clone and Configure

```bash
git clone https://github.com/godwin15/data-engineering-platform.git
cd data-engineering-platform

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt

cp .env.example .env
```

Review and configure the local credentials in `.env`.

### Start Infrastructure

```bash
docker compose up -d --build
docker compose ps
```

Airflow is available at http://localhost:8080.

### Initialize Bronze Data

The repository provides scripts for the following
initialization sequence:

1. `scripts/generate_data.py`
2. `scripts/convert_to_orc.py`
3. `scripts/upload_to_minio.py`
4. `scripts/create_bronze_tables.py`

Run the following commands from the repository root:

    set -a
    source .env
    set +a

    export CLICKHOUSE_HOST=localhost
    export CLICKHOUSE_PORT=8123
    export MINIO_ENDPOINT=localhost:9002

    python scripts/generate_data.py
    python scripts/convert_to_orc.py
    python scripts/upload_to_minio.py
    python scripts/create_bronze_tables.py

Initialize the monitoring schema:

    docker exec -i de_clickhouse clickhouse-client --multiquery < sql/monitoring/create_monitoring_tables.sql

These commands prepare the Bronze layer before executing
the main Airflow pipeline.

### Execute the Pipeline

```bash
docker exec de_airflow_scheduler \
    airflow dags unpause wealth_management_silver_gold

docker exec de_airflow_scheduler \
    airflow dags trigger wealth_management_silver_gold
```

Check execution status:

```bash
docker exec de_airflow_scheduler \
    airflow dags list-runs -d wealth_management_silver_gold
```

Enable hourly monitoring:

```bash
docker exec de_airflow_scheduler \
    airflow dags unpause platform_health_monitoring
```

## Demonstration Commands

| Command | Purpose |
|---|---|
| make start | Start local infrastructure |
| make test | Execute automated unit tests |
| make quality | Run live data quality checks |
| make corruption | Demonstrate corruption detection |
| make lineage | Display operational lineage |
| make lineage-check | Validate and visualize broken lineage |
| make health | Display platform health |
| make schema | Discover an ORC schema |
| make demo | Execute the combined live demonstration |

Run the main Airflow pipeline successfully before
executing the combined live demonstration.

```bash
make test
make demo
make lineage-check
```

## Verified Results

Results observed during local validation:

| Metric | Result |
|---|---|
| Pipeline engine unit tests | 18 passed |
| Data quality unit tests | 40 passed |
| Platform health unit tests | 53 passed |
| Total unit tests | 111 passed |
| Live data quality checks | 71 passed |
| Corruption scenarios | 3 detected |
| Freshness schedule scenarios | 6 passed |
| Main Airflow tasks | 5 successful |
| Automatic scheduled monitoring | Successful |
| Operational lineage | 23 tables, 18 edges |
| Silver monitoring | 10 healthy tables |
| Lineage cycles | 0 |
| Operational parser errors | 0 |

The complete main Airflow pipeline was successfully
executed on November 28, 2026.

Health results represent the observed state at the time
of validation and may change as data becomes stale.

## Continuous Integration

GitHub Actions workflows:

- `.github/workflows/pipeline-engine.yml`
- `.github/workflows/data-quality.yml`
- `.github/workflows/platform-health.yml`

These workflows cover configuration validation,
automated testing and generated lineage consistency.

## Repository Structure

```text
data-engineering-platform/
├── configs/
│   ├── pipelines/
│   ├── lineage/
│   └── health/
├── dags/
├── data_quality/
├── platform_health/
├── scripts/
├── sql/
├── tests/
│   ├── pipelines/
│   ├── data_quality/
│   ├── platform_health/
│   ├── integration/
│   └── fixtures/
├── docs/
├── .github/workflows/
├── docker-compose.yml
├── Dockerfile.airflow
├── Makefile
└── README.md
```

## Design Decisions and Limitations

- This is a local engineering prototype using synthetic data,
  not a production deployment.
- Local credentials are stored in an excluded `.env` file.
- ClickHouse external table metadata may retain storage
  credentials.
- Bronze and Gold freshness and storage monitoring are
  outside the primary Silver monitoring scope.
- Gold financial amounts are not normalized across currencies.
- Source reconciliation validates counts, not full
  record-by-record equivalence.
- DAG associations in the lineage demonstration are explicitly
  assigned rather than automatically discovered.
- Two Silver outputs, clients and advisors, currently have
  no downstream Gold consumers.
- SQLite is intended for lightweight, single-writer monitoring.
- Alerting is local; external notification services are
  outside the project scope.
- CDC and historical client-state experiments are supplementary
  demonstrations rather than the core DATA-2 framework.

## Documentation

- [DATA-3 Architecture](docs/DATA-3.md)
- [Operational Runbook](docs/DATA-3-RUNBOOK.md)
- [Operational Lineage](docs/DATA-3-LINEAGE.md)
- [Lineage Validation](docs/DATA-3-LINEAGE-VALIDATION.md)
