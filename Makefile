.PHONY: install run schedule test lint fmt clean docker-up docker-down

install:
	uv sync --all-extras

run:
	uv run trending-noti

schedule:
	uv run trending-noti --schedule

test:
	uv run pytest tests/ -v --tb=short

lint:
	uvx ruff check src/ tests/

fmt:
	uvx ruff format src/ tests/
	uvx ruff check --fix src/ tests/

clean:
	rm -rf .ruff_cache .pytest_cache dist
	find . -type d -name __pycache__ -exec rm -rf {} +

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down
