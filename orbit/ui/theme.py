from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..config import ThemeConfig


@dataclass(frozen=True)
class ThemeColors:
    accent_glow: str
    accent_soft: str
    accent_faint: str
    accent_dark: str
    background_dark: str
    danger_soft: str


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgba(value: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(value)
    return f"rgba({r}, {g}, {b}, {alpha:.3f})"


def derive_colors(theme: ThemeConfig) -> ThemeColors:
    return ThemeColors(
        accent_glow=rgba(theme.accent, 0.35),
        accent_soft=rgba(theme.accent, 0.14),
        accent_faint=rgba(theme.accent, 0.08),
        accent_dark=theme.border,
        background_dark=theme.background,
        danger_soft=rgba(theme.danger, 0.30),
    )


def css_tokens(theme: ThemeConfig) -> dict[str, str]:
    derived = derive_colors(theme)
    return {
        "@ORBIT_ACCENT@": theme.accent,
        "@ORBIT_ACCENT_SECONDARY@": theme.accent_secondary,
        "@ORBIT_BACKGROUND@": theme.background,
        "@ORBIT_PANEL@": theme.panel,
        "@ORBIT_TEXT@": theme.text,
        "@ORBIT_MUTED@": theme.muted,
        "@ORBIT_BORDER@": theme.border,
        "@ORBIT_HOVER@": theme.hover,
        "@ORBIT_DANGER@": theme.danger,
        "@ORBIT_ACCENT_GLOW@": derived.accent_glow,
        "@ORBIT_ACCENT_SOFT@": derived.accent_soft,
        "@ORBIT_ACCENT_FAINT@": derived.accent_faint,
        "@ORBIT_ACCENT_DARK@": derived.accent_dark,
        "@ORBIT_BACKGROUND_DARK@": derived.background_dark,
        "@ORBIT_DANGER_SOFT@": derived.danger_soft,
    }


def render_css(path: Path, theme: ThemeConfig) -> str:
    css = path.read_text(encoding="utf-8")
    for token, value in css_tokens(theme).items():
        css = css.replace(token, value)
    return css
