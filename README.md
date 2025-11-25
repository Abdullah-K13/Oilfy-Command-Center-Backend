# Oilfy Analytics Backend (FastAPI + Postgres)

A production-grade yet simple FastAPI backend for analytics dashboards with JWT auth,
Postgres, Alembic migrations, and utilities to query materialized views.

## Features

- **FastAPI (async) + SQLAlchemy 2.0 (async) + asyncpg**
- **JWT Auth**: short-lived access tokens, rotating refresh tokens stored in DB
- **Password hashing** with bcrypt (via passlib)
- **Alembic** migrations (async configuration)
- **Materialized Views** helper endpoints (query + refresh)
- **CORS** enabled for your dashboard origins
- **Docker Compose** (app + Postgres)
- **Environment-based settings** (Pydantic Settings)

## Quick Start (Local, with Docker)

1) Copy `.env.example` to `.env` and adjust if needed:

```bash
cp .env.example .env
```

2) Build and start services:

```bash
docker compose up --build -d
```

3) Run DB migrations:

```bash
docker compose exec app alembic upgrade head
```

4) Create an admin user (replace email and password):

```bash
docker compose exec app python scripts/create_superuser.py --email admin@oilfy.local --password Admin123! --name "Admin User"
```

5) Open API docs: http://localhost:8000/docs

### Useful commands

```bash
# stop
docker compose down

# watch logs
docker compose logs -f app
docker compose logs -f db
```

## Project Structure

```
oilfy_backend/
  app/
    api/
      routers/
        auth.py
        analytics.py
      deps.py
    core/
      config.py
      security.py
    db/
      base.py
      session.py
    models/
      user.py
      tokens.py
    schemas/
      auth.py
      user.py
    services/
      auth_service.py
      analytics_service.py
    scrapers/
      registry_scraper.py
    main.py
  alembic/
    env.py
    versions/
      0001_init.py
  alembic.ini
  requirements.txt
  docker-compose.yml
  Dockerfile
  .env.example
  scripts/
    create_superuser.py
  Makefile
  README.md
```

## Security Notes

- Keep `JWT_SECRET` private.
- Use HTTPS in production.
- Limit CORS to trusted domains.
- Consider a WAF / reverse proxy (e.g., Nginx + rate limiting).

## Materialized Views

This scaffold includes an example endpoint to read from Postgres materialized views
and a `REFRESH MATERIALIZED VIEW [CONCURRENTLY]` endpoint. You must create the actual MVs
in your own migrations. A simple example is included in `0001_init.py` (commented).

