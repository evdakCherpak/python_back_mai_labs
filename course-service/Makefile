RUN := uv run --frozen
COMPOSE := cd .. && docker compose
ifeq ($(strip $(wildcard ../.env) $(COMPOSE_ENV_FILES)),)
ifneq ($(wildcard .env),)
COMPOSE += --env-file course-service/.env
endif
endif

.PHONY: install init up down ps logs run migrate
.PHONY: lint format type-check unit integration test coverage e2e check ci

install:
	uv sync --frozen --group dev

init:
	@set -eu; \
	if [ -e ../.env ]; then \
		echo "Keeping existing ../.env"; \
		exit 0; \
	fi; \
	umask 077; \
	tmp=$$(mktemp ../.env.XXXXXX); \
	trap 'rm -f "$$tmp"' EXIT; \
	printf 'COURSE_DB_PASSWORD=' > "$$tmp"; \
	openssl rand -hex 24 >> "$$tmp"; \
	printf 'COURSE_JWT_ALGORITHM=HS256\nCOURSE_JWT_KEY=' >> "$$tmp"; \
	openssl rand -hex 32 >> "$$tmp"; \
	printf 'COURSE_WEBHOOK_KEY=' >> "$$tmp"; \
	openssl rand -hex 32 >> "$$tmp"; \
	ln "$$tmp" ../.env; \
	echo "Created ../.env for local Compose"

up:
	$(COMPOSE) up --build -d --wait --wait-timeout 120

down:
	$(COMPOSE) down

ps:
	$(COMPOSE) ps -a

logs:
	$(COMPOSE) logs --tail=100 -f $(SERVICE)

run:
	$(RUN) uvicorn src.main:app --reload --log-config log-config.yaml

migrate:
	$(RUN) alembic upgrade head

lint:
	$(RUN) ruff check src tests
	$(RUN) black --check --target-version py313 src
	$(RUN) isort --check src
	$(RUN) pylint src

format:
	$(RUN) isort src
	$(RUN) black --target-version py313 src

type-check:
	$(RUN) mypy src

unit:
	$(RUN) pytest tests/unit $(PYTEST_ARGS)

integration:
	$(RUN) pytest tests/integration $(PYTEST_ARGS)

test:
	$(RUN) pytest tests/unit tests/integration $(PYTEST_ARGS)

coverage:
	$(RUN) pytest tests/unit --cov=src --cov-report=
	$(RUN) pytest tests/integration \
		--cov=src \
		--cov-append \
		--cov-report=term-missing \
		--cov-fail-under=75

e2e:
	bash ../scripts/check-compose.sh

check: lint type-check coverage

ci: check e2e
