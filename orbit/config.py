from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ui.layout import LayoutConfig


HEX_DEFAULTS = {
    "accent": "#19BFFF",
    "accent_secondary": "#67E8FF",
    "background": "#050812",
    "panel": "#0C1729",
    "text": "#EAF7FF",
    "muted": "#7F9BB5",
    "border": "#163A5C",
    "hover": "#102A46",
    "danger": "#FF4F7B",
    "connector": "#19BFFF",
    "child_connector": "#67E8FF",
}


def normalize_hex(value: Any, fallback: str) -> str:
    text = str(value or fallback).strip()
    if len(text) == 4 and text.startswith("#"):
        text = "#" + "".join(ch * 2 for ch in text[1:])
    if len(text) != 7 or not text.startswith("#"):
        return fallback
    try:
        int(text[1:], 16)
    except ValueError:
        return fallback
    return text.upper()


@dataclass(frozen=True)
class ThemeConfig:
    name: str
    accent: str
    accent_secondary: str
    background: str
    panel: str
    text: str
    muted: str
    border: str
    hover: str
    danger: str
    connector: str
    connector_opacity: float
    child_connector: str
    child_connector_opacity: float
    connector_width: float
    child_connector_width: float

    @classmethod
    def from_mapping(cls, raw: dict[str, Any] | None) -> "ThemeConfig":
        raw = raw or {}
        def color(key: str) -> str:
            return normalize_hex(raw.get(key), HEX_DEFAULTS[key])

        def opacity(key: str, fallback: float) -> float:
            try:
                return max(0.0, min(1.0, float(raw.get(key, fallback))))
            except (TypeError, ValueError):
                return fallback

        def width(key: str, fallback: float) -> float:
            try:
                return max(0.5, float(raw.get(key, fallback)))
            except (TypeError, ValueError):
                return fallback

        return cls(
            name=str(raw.get("name", "Cyber Blue")),
            accent=color("accent"),
            accent_secondary=color("accent_secondary"),
            background=color("background"),
            panel=color("panel"),
            text=color("text"),
            muted=color("muted"),
            border=color("border"),
            hover=color("hover"),
            danger=color("danger"),
            connector=color("connector"),
            connector_opacity=opacity("connector_opacity", 0.48),
            child_connector=color("child_connector"),
            child_connector_opacity=opacity("child_connector_opacity", 0.65),
            connector_width=width("connector_width", 2.0),
            child_connector_width=width("child_connector_width", 1.5),
        )


@dataclass(frozen=True)
class SubmenuConfig:
    key: str
    label: str
    action: str


@dataclass(frozen=True)
class MenuConfig:
    key: str
    label: str
    position: str
    radius: float
    submenus: tuple[SubmenuConfig, ...]


@dataclass(frozen=True)
class LauncherConfig:
    name: str
    application_id: str
    width: int
    height: int
    menus: tuple[MenuConfig, ...]
    commands: dict[str, str]
    theme: ThemeConfig

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any]) -> "LauncherConfig":
        launcher = mapping.get("launcher", {})
        raw_menus = mapping.get("menus", {})
        commands = {str(k): str(v) for k, v in mapping.get("commands", {}).items()}

        menus: list[MenuConfig] = []
        for key, raw in raw_menus.items():
            submenus: list[SubmenuConfig] = []
            for sub_key, sub_raw in raw.get("submenus", {}).items():
                submenus.append(SubmenuConfig(
                    key=str(sub_key),
                    label=str(sub_raw.get("label", sub_key)),
                    action=str(sub_raw.get("action", "")),
                ))
            menus.append(MenuConfig(
                key=str(key),
                label=str(raw.get("label", key)),
                position=str(raw.get("position", "top")),
                radius=float(raw.get("radius", 80)),
                submenus=tuple(submenus),
            ))

        return cls(
            name=str(launcher.get("name", "Orbit Launcher")),
            application_id=str(launcher.get("application_id", "org.orbit.Launcher")),
            width=int(launcher.get("width", 640)),
            height=int(launcher.get("height", 640)),
            menus=tuple(menus),
            commands=commands,
            theme=ThemeConfig.from_mapping(mapping.get("theme")),
        )

    @classmethod
    def from_file(cls, path: Path) -> "LauncherConfig":
        from .parser import load_config_mapping
        return cls.from_mapping(load_config_mapping(path))


def load_layout_config(path: Path) -> LayoutConfig:
    from .parser import load_layout_mapping
    raw = load_layout_mapping(path).get("layout", {})

    def number(key: str, fallback: float, minimum: float | None = None) -> float:
        try:
            value = float(raw.get(key, fallback))
        except (TypeError, ValueError):
            return fallback
        return max(minimum, value) if minimum is not None else value

    return LayoutConfig(
        engine=str(raw.get("engine", "radial")).lower(),
        anchor=str(raw.get("anchor", "center")),
        margin=number("margin", 60.0, 0.0),
        radius=number("radius", 185.0, 0.0),
        start_angle=number("start_angle", -90.0),
        angular_velocity=number("angular_velocity", 24.0),
        tree_direction=str(raw.get("tree_direction", "right")).lower(),
        tree_indent=number("tree_indent", 165.0, 1.0),
        tree_gap=number("tree_gap", 104.0, 1.0),
        tree_child_indent=number("tree_child_indent", 135.0, 1.0),
        tree_child_gap=number("tree_child_gap", 52.0, 1.0),
        compact_enabled=bool(raw.get("compact_enabled", True)),
        compact_modifier=str(raw.get("compact_modifier", "CTRL")).upper(),
        compact_behavior=str(raw.get("compact_behavior", "hub")).lower(),
        animation_seconds=number("animation_seconds", 0.26, 0.08),
        leave_delay_ms=int(number("leave_delay_ms", 120, 0.0)),
        child_stagger=number("child_stagger", 0.08, 0.0),
    )
