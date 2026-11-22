# Course service

The course service manages courses, assignments, submissions and reviews. The BFF owns user sessions, the coordinator checks immutable source snapshots and the plagiarism service compares solutions. The laboratory implementation exposes REST endpoints and stores outgoing commands in a transactional outbox.

## Local development

Run the following commands from `course-service` with Python 3.13 and uv installed.

```sh
cp .env.example .env
uv sync
uv run python main.py
```

Open `/docs` for interactive documentation and `/service` for the health check.

```sh
uv run pytest
uv run ruff check src tests
uv run mypy src
uv run black --check src
uv run isort --check src
uv run pylint src
uv run radon cc src -s
uv run radon mi src -s
uv run radon hal src
```

## ADR 1 — Course service boundaries

MVC separates HTTP presentation from state but leaves transaction ownership implicit. MVP and MVVM introduce a presenter or view model for an interactive UI owned by the BFF. Conventional layering fits the API, but direct ORM dependencies in handlers would couple the rules to PostgreSQL. We use Clean Architecture with hexagonal ports at the storage, delivery and artifact boundaries.

FastAPI routers translate HTTP input. Application operations authorize actors, coordinate repositories and choose transaction boundaries. The domain implements deadline and selection policy without FastAPI or SQLAlchemy. The composition root supplies concrete adapters. Tests substitute an isolated in-memory Unit of Work with commit and rollback semantics.

Repository and UnitOfWork protocols separate storage from use cases. Adapter translates HTTP responses at the integration boundary. The outbox records the check command in the transaction that creates the attempt. Its dispatcher uses the stable event identifier on each delivery. A receiver must deduplicate repeated delivery after publication succeeds but acknowledgment fails.

## PostgreSQL

Create a PostgreSQL database owned by the application user, set COURSE_DATABASE_URL in the service .env file and run the migration before starting the API.

```sh
createdb course_service
uv run alembic upgrade head
uv run alembic current
```

The [entity relationship diagram](course-service/docs/schema.svg) includes column types and foreign keys. Submission stores the immutable source reference as repository URL and revision. Check runs record retries against that snapshot. Final outcomes are stored separately from editable student choices. A background task finalizes expired assignments and a read of an expired selection uses the same operation.

PostgreSQL transactions take a common transaction-scoped advisory lock to serialize concurrent decisions on attempts, idempotency receipts and deadlines across service processes. This trades throughput for a simple concurrency model suitable for the lab. External artifact requests and outbox publication happen outside this lock.

To run database tests set COURSE_TEST_DATABASE_URL to a separate migrated database. The N+1 experiment creates three courses with assignments, counts four SELECT statements for per-course loading and two with selectinload, then rolls back the sample data. The submission integration test leaves its uniquely identified sample course and submission in the test database.
