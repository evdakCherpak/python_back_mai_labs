# Course API

Administrators create and delete courses, appoint one teacher and manage enrollment. A professor manages assignments and reviews only in their assigned courses. An enrolled student reads active or closed courses, submits immutable revisions and sees only their own attempts, artifacts and reviews.

Courses move between DRAFT, ACTIVE and CLOSED. Assignments have one material URL, 3 to 10 attempts and inclusive calendar dates in Europe/Moscow. Only active courses accept attempts. Every POST from a user requires Idempotency-Key. Reusing the same key with a different operation or payload is a conflict.

Each accepted attempt records a repository URL, immutable revision and a code check command atomically. Duplicate requests do not consume attempts. An automatic check produces a mark from 0 to 100. A technical failure retries the same revision and eventually requests human attention. A failed test suite can legitimately earn zero.

Students may select a completed attempt up to the end of the deadline day. After the deadline the explicit selection wins. Otherwise outstanding checks delay selection, then the best automatic mark wins, with the most recent attempt breaking ties. No attempts means NOT_COMPLETED. A professor reviews the selected attempt after closing. Automatic feedback remains available alongside the manual verdict.

## Resources

| Resource | Operations | Access |
|---|---|---|
| /courses | POST, GET | Admin creates, authenticated actors list visible courses |
| /courses/{id} | GET, PUT, PATCH, DELETE | Admin manages, assigned professor edits descriptive fields and status, enrolled student reads |
| /courses/{id}/students | GET | Admin and assigned professor |
| /courses/{id}/students/{student_id} | POST, DELETE | Admin |
| /assignments | POST, GET | Assigned professor creates, authenticated actors list visible assignments |
| /assignments/{id} | GET, PATCH, DELETE | Assigned professor manages, enrolled student reads |
| /submissions | POST, GET | Enrolled student submits, actors list visible attempts |
| /submissions/{id} | GET | Owner, assigned professor or admin |
| /assignments/{id}/my-selection | PUT | Enrolled student |
| /assignments/{id}/students/{student_id}/selection | GET | Student owner, assigned professor or admin |
| /submissions/{id}/review | POST, PATCH, GET | Assigned professor grades, actors with submission access read |
| /submissions/{id}/artifacts | GET | Same readers as submission |
| /webhooks/checks | POST | Signed checker callback |

All paths use /api/v1. Collections of courses, assignments and submissions accept limit, offset and sort. Assignment and submission lists accept their parent identifier. Success codes are 200 for reads and updates, 201 for creates and 204 for deletes. Invalid input returns 422, missing or invalid credentials 401, insufficient permission 403, missing resources 404, conflicting requests or closed submissions 409 and unavailable artifact storage 503. Errors carry code, message, status, path and request_id.

A successful GET /api/v1/courses?limit=10 with a valid token and no visible courses returns 200 with {"data":[],"pagination":{"offset":0,"limit":10,"total":0}}. An unauthenticated request to the same route returns 401 with code TOKEN_INVALID.
