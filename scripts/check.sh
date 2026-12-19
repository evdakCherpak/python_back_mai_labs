set -eu
cd "$(dirname "$0")/../course-service"
uv run --frozen ruff check src tests
uv run --frozen black --check --target-version py313 src
uv run --frozen isort --check src
uv run --frozen mypy src
uv run --frozen pylint src
uv run --frozen pytest tests/unit --cov=src --cov-report=
uv run --frozen pytest tests/integration --cov=src --cov-append --cov-report=term-missing --cov-fail-under=75
