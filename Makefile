SHELL := /bin/bash
export PATH := $(HOME)/Library/Python/3.9/bin:$(HOME)/.local/bin:$(PATH)
export PYTHONPATH := src:.
RUN := uv run --python 3.11 --no-sync
PY := $(RUN) python

.PHONY: setup up down up-local down-local ingest-seed test-bms ingest-tests anomalies \
        ingest-all test eval app lint fmt reset-graph docs data

setup:
	uv sync --python 3.11 --extra llm --extra ui

up:
	docker compose up -d

down:
	docker compose down

up-local:
	bash scripts/neo4j_local.sh start

down-local:
	bash scripts/neo4j_local.sh stop

ingest-seed:
	$(PY) -m bdt.graph.ingest_seed

docs:
	$(PY) -m bdt.docs.render_docs

test-bms:
	$(PY) scripts/run_bms.py

ingest-tests: test-bms
	$(PY) -m bdt.graph.ingest_tests

anomalies:
	$(PY) -m bdt.anomaly.pipeline

ingest-all: ingest-seed ingest-tests anomalies

test:
	$(RUN) pytest tests --ignore=tests/bms -q

eval:
	$(PY) -m eval.run_eval

app:
	$(RUN) streamlit run app/streamlit_app.py

lint:
	$(RUN) ruff check src tests eval

fmt:
	$(RUN) ruff format src tests eval

reset-graph:
	$(PY) -m bdt.graph.reset
	$(MAKE) ingest-all

data:
	bash scripts/download_nasa.sh
