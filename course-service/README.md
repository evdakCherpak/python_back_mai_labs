# Course service

See the [project setup](../README.md), [business rules and HTTP operations](docs/contract.md), [integration policies](docs/integrations.md), [database schema](docs/schema.svg) and [OpenAPI document](openapi.yaml).

FastAPI loads the checked-in OpenAPI contract and verifies that its path and method inventory matches the registered endpoints. The generated directory contains the reference scaffolding from fastapi-code-generator. The application entry point is src.main:app.

To reproduce the generated reference from this directory:

```sh
uv run --project codegen fastapi-codegen --input openapi.yaml --output generated --output-model-type pydantic_v2.BaseModel --disable-timestamp
```

Set COURSE_JWT_KEY to the trusted verification key and COURSE_WEBHOOK_KEY to a separate signing secret before using authenticated operations. In local development HS256 can use a dedicated random key of at least 32 bytes. Set COURSE_JWT_ALGORITHM explicitly in that case. The service starts with both keys empty and rejects authenticated operations until configured.
