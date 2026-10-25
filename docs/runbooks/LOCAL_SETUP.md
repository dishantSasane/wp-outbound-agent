# Local setup

## Requirements

- Python 3.12+
- Docker with Compose
- A local-only high-entropy bearer token for the temporary M1 bootstrap

## Start

```bash
cp .env.example .env
# Set both APP_DEVELOPMENT_*_TOKEN values in .env; never commit them.
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
docker compose up -d db
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed_cli
.venv/bin/uvicorn app.main:app --reload --port 8000
python3 -m http.server 8080 --directory dist
```

Check liveness at `http://127.0.0.1:8000/api/v1/health`. Swagger is at `/docs`. Protected calls currently use a configured local bearer token only in local/test profiles. Production must replace this bootstrap with secure session/identity-provider authentication; production configuration refuses both development tokens.

## Test

```bash
.venv/bin/pytest
```

The fast suite uses isolated SQLite for feedback speed. PostgreSQL compatibility is separately verified by applying and reverting Alembic migrations against the Compose database.

## Reset local database

This destroys the named local development volume and must only be run intentionally:

```bash
docker compose down -v
docker compose up -d db
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed_cli
```

