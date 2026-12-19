# Enforce inner-layer imports

Source: the session retrospective and [ADR 1](../../README.md#adr-1--course-service-boundaries)

The unit suite must reject direct imports of FastAPI, SQLAlchemy, web modules and infrastructure modules from domain or application code. It must also reject imports of application modules from domain code. Application code may use domain modules. Absolute and package-relative imports must follow the same rules
