# Transaction isolation and deadline finalization

Source: Course Service architecture review and [selection rules](../../course-service/docs/contract.md)

Changes to nested input or returned rows must require an explicit save to affect stored data. Both selection reads and deadline jobs must apply the same finalization rules. Repeated jobs count only newly stored outcomes and preserve batch reads
