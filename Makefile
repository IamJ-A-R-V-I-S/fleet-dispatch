.PHONY: install dev-up dev-down api test lint check

install:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -r backend/requirements-dev.txt

dev-up:
	docker compose up -d db redis

dev-down:
	docker compose down

api:
	. .venv/bin/activate && PYTHONPATH=backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8080

test:
	. .venv/bin/activate && PYTHONPATH=backend pytest backend/tests -q

lint:
	. .venv/bin/activate && ruff check backend scripts

check: lint test
	python3 scripts/check_project.py
