from pathlib import Path

import yaml


def test_openapi_covers_student_workflow():
    contract = yaml.safe_load(Path("openapi.yaml").read_text())
    paths = contract["paths"]
    assert "post" in paths["/api/v1/submissions"]
    assert "put" in paths["/api/v1/assignments/{id}/my-selection"]
    assert {"get", "post", "patch"} <= paths["/api/v1/submissions/{id}/review"].keys()
    assert "get" in paths["/api/v1/submissions/{id}/artifacts"]
