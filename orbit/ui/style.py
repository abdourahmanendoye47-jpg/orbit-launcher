from __future__ import annotations

from pathlib import Path

from gi.repository import Gdk, Gtk

from .theme import render_css
from ..config import ThemeConfig


def load_css(path: Path, theme: ThemeConfig) -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(render_css(path, theme).encode("utf-8"))
    display = Gdk.Display.get_default()
    if display is not None:
        Gtk.StyleContext.add_provider_for_display(
            display,
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
