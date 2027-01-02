import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
import yaml

def get_project_root(marker: str = "pyproject.toml") -> Path:
    """Locate the repository root reliably from any depth."""
    current = Path(__file__).resolve()
    for parent in [current, *current.parents]:
        if (parent / marker).exists():
            return parent
    return Path.cwd().resolve()

def load_yaml(path: str | Path, as_namespace: bool = False) -> Any:
    """Load any YAML file as a dict or dot-accessible SimpleNamespace."""
    with Path(path).open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if as_namespace:
        return json.loads(json.dumps(data), object_hook=lambda d: SimpleNamespace(**d))
    return data

def save_yaml(path: str | Path, data: dict[str, Any]) -> None:
    """Write a dictionary cleanly back to a YAML file (for UI editing)."""
    with Path(path).open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
