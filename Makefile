.PHONY: test preflight up down lint

test:
	python3 -m pytest -q

preflight:
	bash scripts/preflight.sh

up:
	docker compose up -d

down:
	docker compose down

lint:
	ruff check .
