from pathlib import Path

import yaml
from fastapi import FastAPI


def publish_contract(app: FastAPI) -> None:
    document = Path(__file__).resolve().parents[2] / "openapi.yaml"
    contract = yaml.safe_load(document.read_text(encoding="utf-8"))
    runtime = app.openapi()
    runtime_paths = {
        path: set(methods)
        for path, methods in runtime["paths"].items()
        if path.startswith("/api/v1/")
    }
    if runtime_paths != {path: set(methods) for path, methods in contract["paths"].items()}:
        raise RuntimeError("Registered routes differ from the course contract")
    contract["paths"]["/service"] = runtime["paths"]["/service"]
    contract["components"]["schemas"]["ServiceInfo"] = runtime["components"]["schemas"][
        "ServiceInfo"
    ]
    app.openapi_schema = contract
