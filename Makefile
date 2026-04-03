.PHONY: lint fix test test-one check

lint:
	python -m ruff check .
	python -m ruff format --check .

fix:
	python -m ruff check --fix .
	python -m ruff format .

test:
	python -m pytest --cov --cov-report=term-missing

test-one:
	python -m pytest -k "$(t)"

check: lint test
