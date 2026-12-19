# Course service

See the [project setup](../README.md), [business rules and HTTP operations](docs/contract.md), [integration policies](docs/integrations.md), [database schema](docs/schema.svg) and [OpenAPI document](openapi.yaml).

FastAPI loads the checked-in OpenAPI contract and verifies that its path and method inventory matches the registered endpoints. The application entry point is `src.main:app`. Application wiring lives in `src/bootstrap.py`, HTTP routes in `src/web/routers/` and settings in `src/config.py`.

Set COURSE_JWT_KEY to the trusted verification key and COURSE_WEBHOOK_KEY to a separate signing secret before using authenticated operations. In local development HS256 can use a dedicated random key of at least 32 bytes. Set COURSE_JWT_ALGORITHM explicitly in that case. The service starts with both keys empty and rejects authenticated operations until configured.

For the Redis cache, request limits, distributed deadline worker and benchmark see [lab07](docs/lab07.md).

## Where to change a model

| Change | Starting point |
|---|---|
| HTTP request validation or response fields | [Pydantic schemas](src/web/schemas.py) and the [OpenAPI contract](openapi.yaml) |
| Stored columns, keys or relationships | [SQLAlchemy models](src/infrastructure/postgres/models.py) and [database migrations](migrations/versions/) |
| An application's storage, delivery or integration dependency | [Application port protocols](src/application/ports.py) |
| Attempt selection and deadline outcomes | [Domain policies](src/domain/policies.py) and the [business contract](docs/contract.md) |
