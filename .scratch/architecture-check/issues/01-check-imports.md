# Check inner-layer dependencies in CI

Status: complete

Acceptance criteria: [spec](../spec.md)

First run: pytest failed to collect `test_dependency_direction` because the import checker did not exist yet

Verification: all eight import examples and the scan of the current source tree passed in the unit suite, which CI runs through `scripts/check.sh`
