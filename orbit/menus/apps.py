from __future__ import annotations

from dataclasses import dataclass

from gi.repository import Gio, GLib, Gdk, Gtk, Pango

from ..core.search import rank_text
from ..core.state import State
from ..ui.widgets import ResultList


@dataclass(frozen=True)
class AppEntry:
    info: Gio.AppInfo
    id: str
    name: str
    description: str
    name_lower: str
    haystack: str


def load_apps() -> list[AppEntry]:
    apps: list[AppEntry] = []
    seen: set[str] = set()
    for info in Gio.AppInfo.get_all():
        if not info.should_show():
            continue
        app_id = info.get_id() or ""
        if app_id and app_id in seen:
            continue
        if app_id:
            seen.add(app_id)
        name = info.get_name() or "Unnamed application"
        description = info.get_description() or info.get_executable() or "Installed application"
        apps.append(AppEntry(info, app_id, name, description, name.casefold(), f"{name} {description} {app_id}".casefold()))
    return apps


class AppsPage:
    TITLES = {"all": "Applications", "recent": "Recent applications", "favorites": "Favorite applications"}
    LIMIT = 100

    def __init__(self, window, state: State):
        self.window = window
        self.state = state
        self.apps = load_apps()
        self.apps_by_id = {app.id: app for app in self.apps if app.id}
        self.mode = "all"

        self.page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.page.add_css_class("orbit-page")
        for side, value in (("top", 28), ("bottom", 28), ("start", 30), ("end", 30)):
            getattr(self.page, f"set_margin_{side}")(value)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        back = Gtk.Button(label="←  Hub")
        back.add_css_class("orbit-back")
        back.connect("clicked", lambda _b: self.window.show_page("home"))
        header.append(back)
        self.title = Gtk.Label(label=self.TITLES["all"])
        self.title.add_css_class("orbit-page-title")
        self.title.set_xalign(0)
        self.title.set_hexpand(True)
        header.append(self.title)
        self.page.append(header)

        self.results = ResultList(self.launch)
        self.search = self.window.make_search(
            "Search applications…", self.refresh, self.results, self.toggle_favorite
        )
        self.page.append(self.search)
        self.page.append(self.results.scroll)
        self.status = self.window.muted_label()
        self.page.append(self.status)
        self.page.append(self.window.muted_label("↑ ↓ select  ·  Enter launch  ·  Ctrl+D favorite"))

    def widget(self):
        return self.page

    def open(self, mode: str = "all"):
        self.mode = mode
        self.title.set_text(self.TITLES.get(mode, self.TITLES["all"]))
        self.search.set_text("")
        self.refresh()
        self.window.show_page("apps")
        self.search.grab_focus()

    def source(self):
        if self.mode == "recent":
            return [self.apps_by_id[i] for i in self.state.data["recent_apps"] if i in self.apps_by_id]
        if self.mode == "favorites":
            return [self.apps_by_id[i] for i in self.state.data["favorites"] if i in self.apps_by_id]
        favorites = set(self.state.data["favorites"])
        return sorted(self.apps, key=lambda app: (app.id not in favorites, app.name_lower))

    def refresh(self):
        terms = self.search.get_text().casefold().split()
        source = self.source()
        if terms:
            ranked = []
            for app in source:
                score = rank_text(terms, app.name_lower, app.haystack)
                if score is not None:
                    ranked.append((score, app))
            ranked.sort(key=lambda pair: (-pair[0], pair[1].name_lower))
            entries = [app for _score, app in ranked]
        else:
            entries = source
        self.results.set_rows(entries[: self.LIMIT], self.row)
        if not source:
            message = {
                "recent": "Nothing here yet. Launch an application first.",
                "favorites": "No favorites yet. Select an app and press Ctrl+D.",
            }.get(self.mode, "No applications were found.")
            self.status.set_text(message)
        elif terms:
            self.status.set_text(f"{len(entries)} matching applications")
        else:
            self.status.set_text(f"{len(source)} applications · Enter to launch")

    def row(self, app: AppEntry):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        for side, value in (("top", 10), ("bottom", 10), ("start", 12), ("end", 12)):
            getattr(content, f"set_margin_{side}")(value)
        top = Gtk.Label(label=("★ " if app.id in self.state.data["favorites"] else "") + app.name)
        top.set_xalign(0)
        top.set_ellipsize(Pango.EllipsizeMode.END)
        bottom = Gtk.Label(label=app.description)
        bottom.set_xalign(0)
        bottom.set_ellipsize(Pango.EllipsizeMode.END)
        bottom.add_css_class("orbit-muted")
        content.append(top)
        content.append(bottom)
        return content

    def toggle_favorite(self):
        app = self.results.selected_item()
        if app is None or not app.id:
            return
        self.state.toggle_favorite(app.id)
        self.refresh()
        self.results.select_item(app)

    def launch(self, app: AppEntry):
        context = self.window.get_display().get_app_launch_context()
        try:
            launched = app.info.launch([], context)
        except GLib.Error as error:
            self.status.set_text(f"Could not launch application: {error.message}")
            return
        if not launched:
            self.status.set_text("The application could not be launched.")
            return
        if app.id:
            self.state.push_recent("recent_apps", app.id)
        self.window.close()
