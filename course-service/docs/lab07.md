# Redis and Taskiq

Run these commands from the course-service directory. Use one Redis instance, a migrated PostgreSQL database and the same .env file for all three Python processes. Set COURSE_REDIS_URL to the Redis endpoint. For a local instance:

```sh
docker run --rm -d --name course-redis -p 127.0.0.1:6379:6379 redis:7-alpine
uv sync --frozen
uv run alembic upgrade head
```

Start the worker first, then one scheduler and the API in separate terminals:

```sh
uv run taskiq worker src.tasks:broker --workers 1 --ack-type when_executed
uv run taskiq scheduler src.tasks:scheduler --update-interval 1
uv run python main.py
```

## Background work

| Work | Trigger and owner | Recovery |
|---|---|---|
| Finalize assignment outcomes | Taskiq scheduler enqueues course.finalize_deadlines every 60 seconds. A worker runs the existing application operation against PostgreSQL | A database operational error schedules up to three further attempts with increasing delays (5, 10 and 15 seconds by default). Later periodic runs also discover overdue assignments. The transaction lock and unique assignment/student pair protect the selected attempt from duplicate delivery |
| Request an automatic code check | The submission transaction records a command in the existing Outbox. Its publisher interface remains the boundary to the external coordinator | Existing outbox and inbox identifiers preserve at-least-once delivery semantics. Taskiq does not execute student code |
| Expire artifact cache entries and rate windows | Redis TTL handles expiration without a periodic cleanup job | A later authorized read can populate a missing cache entry |

The queue uses Redis Streams with acknowledgment after execution. Delayed retries are stored separately from the periodic schedule. The worker does not need a task result backend because outcomes are committed in PostgreSQL. Set COURSE_DEADLINE_INTERVAL, COURSE_DEADLINE_RETRIES and COURSE_DEADLINE_RETRY_DELAY to tune the schedule. The periodic interval controls discovery latency, not the Moscow deadline boundary.

## Artifact reads

The API authorizes the caller against PostgreSQL, charges their Redis rate window and returns report links already supplied by the webhook when available. External lookups use Cache Aside. Keys include the service prefix, submission ID, run ID and run status. This isolates retries and prevents an in-flight read for a previous status from repopulating the current key. Successful webhook state changes invalidate the run after commit. Rejected, rolled-back and duplicate events preserve the cache.

Cache successful nonempty lists of stable URLs for 60 seconds. URLs containing query parameters bypass caching, including signed download URLs. The upstream should indicate time-limited URLs using query parameters or disable caching if it issues expiring opaque paths. External errors are not cached. Cache access failures fall back to the reader. A limiter outage returns 503 while quota exhaustion returns 429 with Retry-After in seconds. Both reported and externally obtained links count toward the fixed window. The atomic Redis script starts the window on the first permitted request.

| Environment setting | Default | Purpose |
|---|---|---|
| COURSE_REDIS_URL | unset | Redis connection. With no URL the API runs standalone without caching or rate limiting. The distributed worker and scheduler require the URL |
| COURSE_REDIS_PREFIX | course | Namespace shared by all instances of this deployment |
| COURSE_REDIS_TIMEOUT | 2 seconds | Redis API connection and operation timeout |
| COURSE_ARTIFACT_CACHE_ENABLED | true | Set false to disable only the cache |
| COURSE_ARTIFACT_CACHE_TTL | 60 seconds | Maximum age for cached links |
| COURSE_ARTIFACT_LIMIT | 30 | Requests allowed per authenticated user |
| COURSE_ARTIFACT_WINDOW | 60 seconds | Rate window length |

## Verification

Run the unit-level Taskiq test without network services with `uv run pytest tests/test_lab07.py -k redelivery`. To run the full integration suite, set COURSE_TEST_DATABASE_URL to a disposable migrated PostgreSQL database and COURSE_TEST_REDIS_URL to a disposable Redis database. Run `uv run pytest`. The process tests start a worker and scheduler and exercise both successful finalization and a failed database connection through the complete retry cycle.

Run `uv run pytest -qs tests/test_lab07.py -k compare_cache_modes` to repeat the measurement. The test makes ten sequential authorized requests for one submission against real Redis, with a deterministic 10 ms simulated artifact-storage delay. First-request latency includes the cold lookup. Subsequent latency is the median of requests 2 through 10. One local run gave:

| Cache | External reads | First request | Median subsequent request |
|---|---:|---:|---:|
| Disabled | 10 | 19.3 ms | 14.9 ms |
| Enabled | 1 | 20.8 ms | 3.1 ms |
