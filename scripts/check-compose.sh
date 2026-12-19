set -eu
unset DOCKER_DEFAULT_PLATFORM

cd "$(dirname "$0")/.."

project="course-lab08-$(openssl rand -hex 6)"

export COURSE_DB_PASSWORD="$(openssl rand -hex 24)"
export COURSE_JWT_KEY="$(openssl rand -hex 32)"
export COURSE_WEBHOOK_KEY="$(openssl rand -hex 32)"
export COURSE_JWT_ALGORITHM=HS256
export COURSE_ARTIFACT_LIMIT=1
export COURSE_PORT=0
export COURSE_JWT_ISSUER=course-labs
export COURSE_JWT_AUDIENCE=course-service

env_file=course-service/.env
if [ ! -f "$env_file" ]; then
    env_file=/dev/null
fi

compose() {
    docker compose --env-file "$env_file" -p "$project" "$@"
}

trap 'compose down --volumes --remove-orphans' EXIT

compose build course-service
compose up -d --wait --wait-timeout 120

address=$(compose port course-service 8000)
export COURSE_E2E_URL="http://$address"
test "$(compose exec -T course-service id -u)" = 10001

(
    cd course-service && uv run --frozen pytest -q tests/e2e
)
