# SentinelAI Backend Architecture

This backend uses a layered design:

- API layer in `app/api` for FastAPI routers and request dependencies.
- Service layer in `app/services` for business rules.
- Repository layer in `app/repositories` for database access.
- ORM models in `app/models` for SQLAlchemy entities.
- Pydantic schemas in `app/schemas` for request and response contracts.

The initial release intentionally avoids AI inference and video processing. It provides the commercial-grade foundation for authentication, authorization, health checks, CRUD workflows, observability, and deployment.