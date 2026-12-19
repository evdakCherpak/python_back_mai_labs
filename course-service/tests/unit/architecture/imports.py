import ast
from importlib.util import resolve_name


def imported_modules(source: str, package: str):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = resolve_name("." * node.level + (node.module or ""), package)
            if module == "src":
                yield from (f"src.{alias.name}" for alias in node.names)
            else:
                yield module


def forbidden_imports(source: str, package: str) -> list[str]:
    forbidden = {"src.web", "src.infrastructure", "fastapi", "sqlalchemy"}
    if package.split(".")[1] == "domain":
        forbidden.add("src.application")
    return [
        module
        for module in imported_modules(source, package)
        if any(module == name or module.startswith(name + ".") for name in forbidden)
    ]
