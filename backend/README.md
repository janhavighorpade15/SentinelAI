# SentinelAI Backend

SentinelAI is the backend foundation for an AI-powered CCTV video analytics platform. This repository provides the production scaffolding for authentication, camera management, alerts, events, health checks, structured logging, Docker deployment, and Alembic migrations.

## Tech Stack

- Python 3.12
- FastAPI
- SQLAlchemy 2.0
- Alembic
- PostgreSQL
- Redis
- Pydantic v2
- JWT authentication
- Passlib bcrypt hashing
- Pytest
- Docker and Docker Compose

## Local Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and adjust values.
4. Run database migrations:

```bash
alembic upgrade head
```

5. Start the API:

```bash
uvicorn main:app --reload
```

## Docker

Start the full stack with PostgreSQL, Redis, and the backend service:

```bash
docker compose up --build
```

## Environment Variables

- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `REFRESH_TOKEN_EXPIRE_DAYS`
- `CORS_ORIGINS`
- `LOG_LEVEL`
- `RATE_LIMIT_ENABLED`
- `RATE_LIMIT_REQUESTS`
- `RATE_LIMIT_WINDOW_SECONDS`

## API Endpoints

- `GET /`
- `GET /health`
- `GET /ready`
- `GET /live`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/users`
- `GET /api/v1/cameras`
- `GET /api/v1/alerts`
- `GET /api/v1/events`

Swagger is available at `/docs` and the OpenAPI spec is exposed at `/openapi.json`.