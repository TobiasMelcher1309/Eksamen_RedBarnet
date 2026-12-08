.PHONY: install install-dev run test lint format check audit

install:
	python -m pip install -r requirements.txt

install-dev:
	python -m pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload

test:
	pytest

lint:
	ruff check .

format:
	ruff format .

check:
	ruff format --check .
	ruff check .
	pytest

audit:
	pip-audit -r requirements.txt
