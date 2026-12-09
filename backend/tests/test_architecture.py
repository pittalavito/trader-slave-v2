"""Import rules between the backend parts, checked on every run so nobody breaks them by mistake.

- The engine is closed: it imports only itself and the shared values, ids and enums (app.core.models), errors and logs of app.core.
- Repositories and table files never use services, controllers or the API data (requests, responses).
"""

import ast
from collections.abc import Callable
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
ENGINE_ALLOWED = (
    "app.engine",
    "app.core.models.value_models",
    "app.core.models.id_models",
    "app.core.models.enums",
    "app.core.errors",
    "app.core.observability",
)


def _imports(path: Path) -> list[str]:
    modules = []
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
        elif isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
    return [module for module in modules if module == "app" or module.startswith("app.")]


def _violations(files: list[Path], is_allowed: Callable[[str], bool]) -> list[str]:
    return [f"{path.relative_to(APP)}: {module}" for path in files for module in _imports(path) if not is_allowed(module)]


def test_engine_imports_only_itself_and_core_basics() -> None:
    files = sorted((APP / "engine").rglob("*.py"))
    assert _violations(files, lambda module: module.startswith(ENGINE_ALLOWED)) == []


DB_FILE_NAMES = ("tables.py", "columns.py", "query_params.py", "query_results.py")
API_OR_LOGIC_PARTS = (".services", "_service", ".controllers", "_controller", ".requests", ".responses")


def test_repositories_do_not_use_services_or_controllers() -> None:
    files = sorted(path for path in APP.glob("modules/**/*.py") if path.name.endswith("_repository.py") or path.name in DB_FILE_NAMES)
    assert files
    assert _violations(files, lambda module: not any(part in module for part in API_OR_LOGIC_PARTS)) == []
