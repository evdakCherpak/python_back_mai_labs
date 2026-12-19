from pathlib import Path

import pytest

from .imports import forbidden_imports


@pytest.mark.parametrize(
    ("statement", "package", "expected"),
    [
        ("import fastapi as web", "src.domain", ["fastapi"]),
        ("from sqlalchemy.orm import Session", "src.application", ["sqlalchemy.orm"]),
        ("from src import web", "src.application", ["src.web"]),
        ("from ..infrastructure import memory", "src.application", ["src.infrastructure"]),
        ("from ..application import ports", "src.domain", ["src.application"]),
        ("from ...web import schemas", "src.domain.nested", ["src.web"]),
        ("from src.domain import policies", "src.application", []),
        ("from .ports import Repository", "src.application", []),
    ],
)
def test_dependency_direction(statement, package, expected):
    assert forbidden_imports(statement, package) == expected


def test_inner_layers_follow_dependency_direction():
    root = Path(__file__).resolve().parents[3]
    violations = []
    for layer in ("domain", "application"):
        for path in sorted((root / "src" / layer).rglob("*.py")):
            relative = path.relative_to(root)
            package = ".".join(relative.parent.parts)
            for name in forbidden_imports(path.read_text(encoding="utf-8"), package):
                violations.append(f"{relative} imports {name}")
    assert not violations, "\n".join(violations)
