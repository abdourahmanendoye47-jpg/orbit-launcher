from __future__ import annotations

import os
import sys
import ctypes.util
from pathlib import Path

from .core.renderer import bootstrap_renderer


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


if __name__ == "__main__":
    preload_layer_shell()

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gdk, Gtk

from .config import LauncherConfig, load_layout_config
from .menus.apps import AppsPage
from .menus.files import FilesPage
from .menus.power import PowerPage
from .core.state import State
from .ui.hub import HubView
from .ui.style import load_css


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "orbit.config"
DEFAULT_STYLE = PROJECT_ROOT / "config" / "style.css"
DEFAULT_LAYOUT = PROJECT_ROOT / "config" / "orbit.layout"

try:
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk4LayerShell as LayerShell
except (ValueError, ImportError):
    LayerShell = None


class OrbitWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application, config: LauncherConfig, layout):
        super().__init__(application=application)
        self.config = config
        self.set_title(config.name)
        self.set_decorated(False)
        self.add_css_class("orbit-window")

        self.use_layer = self.setup_layer_shell()
        if not self.use_layer:
            self.set_default_size(config.width, config.height)
            self.set_resizable(False)

        self.state = State()
        self.hub = HubView(self, config, layout)
        self.apps = AppsPage(self, self.state)
        self.files = FilesPage(self, self.state)
        self.power = PowerPage(self)

        self.stack = Gtk.Stack()
        self.stack.add_css_class("orbit-stack")
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(180)
        self.stack.add_named(self.hub.widget(), "home")
        self.stack.add_named(self.apps.widget(), "apps")
        self.stack.add_named(self.files.widget(), "files")
        self.stack.add_named(self.power.widget(), "power")
        self.stack.add_named(self.power.confirm_widget(), "confirm")
        self.set_child(self.stack)

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key_pressed)
        keys.connect("key-released", self._on_key_released)
        self.add_controller(keys)

    def setup_layer_shell(self):
        if LayerShell is None or os.environ.get("CIRCULAR_LAUNCHER_NO_LAYER"):
            return False
        try:
            if not LayerShell.is_supported():
                return False
            LayerShell.init_for_window(self)
            LayerShell.set_namespace(self, "orbit-launcher")
            LayerShell.set_layer(self, LayerShell.Layer.OVERLAY)
            LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.EXCLUSIVE)
            LayerShell.set_exclusive_zone(self, -1)
            for edge in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM, LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
                LayerShell.set_anchor(self, edge, True)
            return True
        except Exception:
            return False

    def show_page(self, name: str):
        self.hub.collapse_all()
        self.stack.set_visible_child_name(name)

    def activate_menu(self, key: str):
        if key == "apps":
            self.apps.open("all")
        elif key == "files":
            self.files.open("search")
        elif key == "power":
            self.show_page("power")

    def activate_action(self, action: str):
        menu, _, action_name = action.partition(".")
        if menu == "apps":
            self.apps.open(action_name if action_name in {"all", "recent", "favorites"} else "all")
        elif menu == "files":
            self.files.open(action_name if action_name in {"search", "recent", "home"} else "search")
        elif menu == "power":
            self.show_page("power")
            if action_name == "lock":
                self.power.lock_session()
            elif action_name == "logout":
                self.power.ask_logout()
            elif action_name == "shutdown":
                self.power.ask_shutdown()

    def page_shell(self, title: str):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.add_css_class("orbit-page")
        for side, value in (("top", 28), ("bottom", 28), ("start", 30), ("end", 30)):
            getattr(page, f"set_margin_{side}")(value)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        back = Gtk.Button(label="←  Hub")
        back.add_css_class("orbit-back")
        back.connect("clicked", lambda _b: self.show_page("home"))
        header.append(back)
        heading = Gtk.Label(label=title)
        heading.add_css_class("orbit-page-title")
        heading.set_xalign(0)
        heading.set_hexpand(True)
        header.append(heading)
        page.append(header)
        return page

    @staticmethod
    def muted_label(text: str = "", wrap: bool = False):
        label = Gtk.Label(label=text)
        label.add_css_class("orbit-muted")
        label.set_xalign(0)
        label.set_wrap(wrap)
        return label

    @staticmethod
    def make_search(placeholder, on_change, results, on_ctrl_d=None):
        entry = Gtk.SearchEntry()
        entry.set_placeholder_text(placeholder)
        entry.connect("search-changed", lambda _e: on_change())
        entry.connect("activate", lambda _e: results.activate_selected())
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

        def pressed(_controller, keyval, _keycode, modifiers):
            if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
                results.move(1); return True
            if keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
                results.move(-1); return True
            if on_ctrl_d is not None and keyval in (Gdk.KEY_d, Gdk.KEY_D) and modifiers & Gdk.ModifierType.CONTROL_MASK:
                on_ctrl_d(); return True
            return False

        keys.connect("key-pressed", pressed)
        entry.add_controller(keys)
        return entry

    def _on_key_pressed(self, _controller, keyval, _keycode, _state):
        if keyval in (Gdk.KEY_Control_L, Gdk.KEY_Control_R):
            if self.stack.get_visible_child_name() == "home":
                self.hub.set_compact(True)
                return True
        if keyval == Gdk.KEY_Escape:
            if self.stack.get_visible_child_name() != "home":
                self.show_page("home")
            else:
                self.close()
            return True
        return False

    def _on_key_released(self, _controller, keyval, _keycode, _state):
        if keyval in (Gdk.KEY_Control_L, Gdk.KEY_Control_R):
            if self.stack.get_visible_child_name() == "home":
                self.hub.set_compact(False)
                return True
        return False


class OrbitApplication(Gtk.Application):
    def __init__(self, config_path: Path, layout_path: Path):
        self.config = LauncherConfig.from_file(config_path)
        self.layout = load_layout_config(layout_path)
        super().__init__(application_id=self.config.application_id)

    def do_activate(self):
        if self.get_windows():
            self.get_windows()[0].close()
            return
        self.window = OrbitWindow(self, self.config, self.layout)
        self.window.present()


def main() -> int:
    config_path = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG).expanduser().resolve()
    layout_path = config_path.parent / "orbit.layout"
    bootstrap_renderer(config_path)
    config = LauncherConfig.from_file(config_path)
    layout = load_layout_config(layout_path) if layout_path.exists() else None
    style_path = config_path.parent / "style.css"
    load_css(style_path if style_path.exists() else DEFAULT_STYLE, config.theme)
    app = OrbitApplication(config_path, layout_path)
    return app.run([])


if __name__ == "__main__":
    raise SystemExit(main())
