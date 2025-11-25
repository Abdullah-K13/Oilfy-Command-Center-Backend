.PHONY: up down logs migrate head seed fmt lint

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f app

migrate:
	docker compose exec app alembic upgrade head

head:
	docker compose exec app alembic heads

seed:
	docker compose exec app python scripts/create_superuser.py --email admin@oilfy.local --password Admin123! --name "Admin"

