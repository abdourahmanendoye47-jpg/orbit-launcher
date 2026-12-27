#!/usr/bin/env python3
from __future__ import annotations

import ctypes.util
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
DEFAULT_CONFIG = ROOT / "config" / "orbit.config"


def resolve_config_path(argv: list[str]) -> Path:
    skip_next = False
    for arg in argv:
        if skip_next:
            skip_next = False
            continue
        if arg == "--renderer":
            skip_next = True
            continue
        if arg.startswith("--renderer=") or arg.startswith("-"):
            continue
        return Path(arg).expanduser().resolve()
    return DEFAULT_CONFIG


def preload_layer_shell() -> None:
    if os.environ.get("CIRCULAR_LAUNCHER_NO_LAYER") or not os.environ.get("WAYLAND_DISPLAY"):
        return
    existing = os.environ.get("LD_PRELOAD", "")
    if "layer-shell" in existing:
        return
    library = ctypes.util.find_library("gtk4-layer-shell")
    if not library:
        return
    os.environ["LD_PRELOAD"] = f"{library}:{existing}" if existing else library
    os.execv(sys.executable, [sys.executable, *sys.argv])


def main() -> int:
    config_path = resolve_config_path(sys.argv[1:])
    preload_layer_shell()

    # Put the config path first so orbit.main can resolve it, but preserve
    # renderer/verbose switches for the renderer bootstrap.
    preserved = []
    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--renderer" and i + 1 < len(sys.argv):
            preserved.extend((arg, sys.argv[i + 1]))
            i += 2
            continue
        if arg.startswith("--renderer=") or arg in {"--verbose", "-v"}:
            preserved.append(arg)
        i += 1
    sys.argv[:] = [sys.argv[0], str(config_path), *preserved]

    from orbit.main import main as orbit_main
    return orbit_main()


if __name__ == "__main__":
    raise SystemExit(main())
