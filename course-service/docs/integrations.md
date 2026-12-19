# HTTP integrations

| Peer | Direction | Operation | Failure policy |
|---|---|---|---|
| Artifact storage | Outgoing | GET /submissions/{id}/artifacts returns a JSON array of report URLs | Total timeout includes waiting for a concurrency slot and backoff. Only a transport error or a 5xx response retries the idempotent read. Invalid content and non-retriable errors fail with 503. Consecutive failures open the circuit for a configurable cooldown |
| Code checker | Incoming | POST /api/v1/webhooks/checks records progress, completion or a technical failure | Authenticate the exact bytes with HMAC-SHA256. An event ID is retained in the same PostgreSQL transaction as the result. Acknowledge only after commit. The sender retries unacknowledged events with the same event ID and a fresh timestamp |

Clients submit a repository URL and a 40-character commit identifier. The code check command carries both in the outbox. The receiver uses its run ID to report progress. A technical failure creates a new run for the same immutable revision up to COURSE_MAX_CHECK_RUNS. Duplicate and late notifications cannot overwrite a completed run.

The BFF authenticates the user externally. The service verifies JWTs using the configured issuer, audience, algorithm and trusted verification key. Production RS256 uses the public signing key from the identity provider. Roles may be supplied by realm_access.roles or the role claim. Both online Keycloak calls and a running broker are outside the laboratory setup.

## Signing a callback

Use the raw JSON request body, an ASCII Unix timestamp in seconds and a shared secret configured outside source control. X-Signature is the lowercase hexadecimal HMAC-SHA256 of timestamp, a single period and the raw body. X-Timestamp carries the same timestamp. COURSE_WEBHOOK_SKEW defaults to 300 seconds. A completed event requires the automatic mark and verdict.

```json
{"event_id":"2f947252-686d-4c54-abe3-9eb951134a11","submission_id":"84e6bbfc-5d49-43ea-bac4-2bc3c72042b9","run_id":"e53f6643-5fc6-4643-9222-f197c71cc320","status":"COMPLETED","mark":90,"verdict":"PASSED","feedback":"All required tests passed"}
```

The outbox publisher receives an event envelope with a stable id, topic and payload. The lab tests inject a publisher and verify redelivery after failure. Production wiring may supply a broker adapter without changing the use cases.

Completed callbacks can include artifact_urls. The service validates these URLs, stores them with the check run and authorizes the reader before returning them. When the callback omits them, the service obtains the links through its HTTP adapter. Each HTTP request has one timeout budget across slot acquisition, retries and response reads.
