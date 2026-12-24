"""Central TOML configuration loader for EcoTwin."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import tomllib

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "configs" / "ecotwin.toml"

@lru_cache(maxsize=8)
def _read_config(path_string: str) -> dict:
    path = Path(path_string)
    with path.open("rb") as file:
        return tomllib.load(file)

def load_config(path: str | Path | None = None) -> dict:
    """Load config; use configs/ecotwin.toml when no path is supplied."""
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if not config_path.is_absolute():
        config_path = PROJECT_ROOT / config_path
    config_path = config_path.resolve()
    if not config_path.is_file():
        raise FileNotFoundError(f"EcoTwin TOML configuration not found: {config_path}")
    return _read_config(str(config_path))

def resolve_project_path(value: str | Path) -> Path:
    """Resolve a project-relative path independently of the shell's directory."""
    candidate = Path(value)
    return candidate if candidate.is_absolute() else (PROJECT_ROOT / candidate).resolve()

def clear_config_cache() -> None:
    """Clear cached TOML values (useful in tests after editing the file)."""
    _read_config.cache_clear()
