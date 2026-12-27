from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


VALID_RENDERERS = frozenset({"auto", "opengl", "software", "cairo"})


@dataclass(frozen=True)
class RendererSelection:
    mode: str
    reason: str
    software: bool = False
    details: tuple[str, ...] = ()


_PROBE_CODE = r'''
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

app = Gtk.Application(application_id="org.orbit.RendererProbe")


def activate(application):
    window = Gtk.ApplicationWindow(application=application)
    window.set_default_size(16, 16)
    window.set_opacity(0.0)
    window.present()
    GLib.timeout_add(80, application.quit)


app.connect("activate", activate)
raise SystemExit(app.run([]))
'''



def renderer_override(argv: list[str]) -> str | None:
    for index, arg in enumerate(argv):
        if arg == "--renderer" and index + 1 < len(argv):
            value = argv[index + 1].strip().lower()
            if value in VALID_RENDERERS:
                return value
        elif arg.startswith("--renderer="):
            value = arg.split("=", 1)[1].strip().lower()
            if value in VALID_RENDERERS:
                return value
    return None


def renderer_from_config(path: Path) -> tuple[str, bool]:
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return "auto", False

    renderer = data.get("renderer", {})
    if not isinstance(renderer, dict):
        return "auto", False

    mode = str(renderer.get("mode", "auto")).strip().lower()
    if mode not in VALID_RENDERERS:
        mode = "auto"
    verbose = bool(renderer.get("verbose", False))
    return mode, verbose


def _probe(opengl_software: bool) -> tuple[bool, str]:
    env = os.environ.copy()
    env["GSK_RENDERER"] = "opengl"
    if opengl_software:
        env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    else:
        env.pop("LIBGL_ALWAYS_SOFTWARE", None)

    try:
        completed = subprocess.run(
            [sys.executable, "-c", _PROBE_CODE],
            env=env,
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)

    diagnostic = "\n".join(
        part.strip() for part in (completed.stdout, completed.stderr) if part.strip()
    )
    failure_markers = (
        "Failed to realize renderer",
        "Unable to create a GL context",
        "No EGL configuration available",
        "GskGLRenderer",
    )
    failed = any(marker in diagnostic for marker in failure_markers)
    return completed.returncode == 0 and not failed, diagnostic


def choose_renderer(mode: str) -> RendererSelection:
    mode = mode if mode in VALID_RENDERERS else "auto"

    if mode == "cairo":
        return RendererSelection("cairo", "explicit configuration", details=(
            "Renderer forced to Cairo by configuration or CLI.",
        ))

    if mode == "opengl":
        return RendererSelection("opengl", "explicit configuration", details=(
            "Renderer forced to OpenGL by configuration or CLI.",
            "No compatibility probe is performed in explicit OpenGL mode.",
        ))

    if mode == "software":
        return RendererSelection("opengl", "explicit software mode", software=True, details=(
            "OpenGL renderer forced to software mode.",
            "LIBGL_ALWAYS_SOFTWARE=1 will be applied only to Orbit.",
        ))

    details = []
    ok, diagnostic = _probe(opengl_software=False)
    if ok:
        details.append("Hardware/OpenGL probe succeeded.")
        return RendererSelection(
            "opengl",
            "hardware OpenGL probe succeeded",
            details=tuple(details),
        )

    details.append("Hardware/OpenGL probe failed.")
    if diagnostic:
        details.append(diagnostic)

    software_ok, software_diagnostic = _probe(opengl_software=True)
    if software_ok:
        details.append("Software OpenGL (llvmpipe) probe succeeded.")
        return RendererSelection(
            "opengl",
            "llvmpipe probe succeeded",
            software=True,
            details=tuple(details),
        )

    details.append("Software OpenGL (llvmpipe) probe failed.")
    if software_diagnostic:
        details.append(software_diagnostic)
    details.append("Falling back to Cairo.")
    return RendererSelection(
        "cairo",
        "hardware and software OpenGL probes failed",
        details=tuple(details),
    )


def apply_selection(selection: RendererSelection) -> None:
    os.environ["GSK_RENDERER"] = selection.mode
    if selection.software:
        os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
    else:
        os.environ.pop("LIBGL_ALWAYS_SOFTWARE", None)


def bootstrap_renderer(config_path: Path, argv: list[str] | None = None) -> RendererSelection:
    args = list(sys.argv[1:] if argv is None else argv)
    mode_override = renderer_override(args)
    configured_mode, configured_verbose = renderer_from_config(config_path)
    verbose = configured_verbose or "--verbose" in args or "-v" in args
    mode = mode_override or configured_mode

    # An explicit environment choice wins over automatic probing.
    if mode == "auto" and os.environ.get("GSK_RENDERER"):
        selection = RendererSelection(
            os.environ["GSK_RENDERER"],
            "GSK_RENDERER already set in the environment",
            software=os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1",
            details=(
                "Renderer selection was supplied by the environment.",
                f"GSK_RENDERER={os.environ['GSK_RENDERER']}",
            ),
        )
    else:
        selection = choose_renderer(mode)
        apply_selection(selection)

    result = f"[Orbit] Renderer: {selection.mode}"
    if selection.software:
        result += " + llvmpipe"
    print(result, file=sys.stderr)

    if verbose:
        print("[Orbit] Renderer details:", file=sys.stderr)
        print(f"[Orbit]   Requested mode: {mode}", file=sys.stderr)
        print(f"[Orbit]   Selection reason: {selection.reason}", file=sys.stderr)
        if selection.details:
            for detail in selection.details:
                for line in detail.splitlines() or [detail]:
                    print(f"[Orbit]   {line}", file=sys.stderr)

    return selection
