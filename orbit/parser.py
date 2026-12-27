from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    pass


def _load_toml(path: Path) -> dict[str, Any]:
    path = Path(path).expanduser().resolve()
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"Configuration file not found: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"The root of {path.name} must be a TOML table.")
    return data


def load_config_mapping(path: Path) -> dict[str, Any]:
    data = _load_toml(path)
    if "launcher" not in data or "menus" not in data:
        raise ConfigError("orbit.config requires [launcher] and [menus] sections.")
    return data


def load_layout_mapping(path: Path) -> dict[str, Any]:
    data = _load_toml(path)
    layout = data.get("layout", data)
    if not isinstance(layout, dict):
        raise ConfigError("orbit.layout requires a [layout] TOML table.")
    return {"layout": layout}
