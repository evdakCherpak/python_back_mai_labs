# Course service

## Make commands

Run commands in `course-service/` or use `make -C course-service <target>` from the repository root.
For local development with Docker Compose v2 and OpenSSL, run the following once to generate local credentials and start the stack.

```sh
make init
make up
make ps
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Use `make logs SERVICE=course-service` to follow the API and `make down` to stop the stack while keeping data. Run `make up` again after code changes.

`make init` creates `course-service/.env` with a database password and separate HS256 JWT and webhook secrets. It preserves an existing file. Local Compose commands, `make migrate` and `make run` share this file. Host processes need locally reachable dependency URLs. The E2E target overrides credentials and the published port for its disposable stack.

With Python 3.13 and uv installed, run `make install`, then choose a check.

| Command | Scope |
|---|---|
| `make unit PYTEST_ARGS="-q -k deadline"` | Filter unit tests without Docker |
| `make test` | Unit and integration suites, using Docker for Testcontainers |
| `make lint`, `make type-check` | Static checks |
| `make format` | Apply isort and Black to `src/` |
| `make check` | Static checks and both suites with the 75% coverage gate |
| `make ci` | Full checks plus an isolated Compose E2E run |

## Service overview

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
