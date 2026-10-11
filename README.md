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
