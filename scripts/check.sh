set -eu

cd "$(dirname "$0")/../course-service"
exec make check
