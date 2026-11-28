
PYTHON := .venv/bin/python

.PHONY: start test quality health lineage corruption demo

start:
	docker compose up -d

test:
	PYTHONPATH=. $(PYTHON) -m unittest discover -s tests/pipelines
	PYTHONPATH=. $(PYTHON) -m unittest discover -s tests/data_quality
	PYTHONPATH=. $(PYTHON) -m unittest discover -s tests/platform_health

quality:
	@set -a; . ./.env; set +a; CLICKHOUSE_HOST=localhost CLICKHOUSE_PORT=8123 PYTHONPATH=. $(PYTHON) -m data_quality.runner

health:
	@set -a; . ./.env; set +a; CLICKHOUSE_HOST=localhost CLICKHOUSE_PORT=8123 PYTHONPATH=. $(PYTHON) -m platform_health.console --silver-only --state runtime/silver_health.db

lineage:
	PYTHONPATH=. $(PYTHON) -m platform_health.console --lineage

corruption:
	@set -a; . ./.env; set +a; CLICKHOUSE_HOST=localhost CLICKHOUSE_PORT=8123 PYTHONPATH=. $(PYTHON) tests/integration/test_automatic_guards.py

demo:
	@echo "=== DATA QUALITY ==="
	$(MAKE) quality
	@echo "=== CORRUPTION DETECTION ==="
	$(MAKE) corruption
	@echo "=== DATA LINEAGE ==="
	$(MAKE) lineage
	@echo "=== PLATFORM HEALTH ==="
	$(MAKE) health

.PHONY: schema
schema:
	$(PYTHON) scripts/discover_bronze_schema.py $(FILE) --table $(TABLE)

.PHONY: lineage-check
lineage-check:
	PYTHONPATH=. $(PYTHON) scripts/demo_lineage_validation.py
