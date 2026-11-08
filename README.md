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
