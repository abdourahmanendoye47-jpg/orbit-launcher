from __future__ import annotations

import heapq
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from gi.repository import Gio, GLib, Gdk, Gtk, Pango

from ..core.search import rank_text
from ..core.state import State
from ..ui.widgets import ResultList


def shorten_home(path: str) -> str:
    home = str(Path.home())
    return "~" + path[len(home):] if path.startswith(home) else path


class FilesPage:
    TITLES = {"search": "Files", "recent": "Recent files", "home": "Home"}
    RESULT_LIMIT = 40
    INDEX_MAX_ITEMS = 300_000
    INDEX_TTL_SECONDS = 300
    IGNORED_DIRS = frozenset({"node_modules", "__pycache__", "venv"})

    def __init__(self, window, state: State):
        self.window = window
        self.state = state
        self.fzf_path = shutil.which("fzf")
        self.mode = "search"
        self.index: list[str] = []
        self.index_lower: list[str] = []
        self.index_blob = ""
        self.index_time = 0.0
        self.indexing = False
        self.generation = 0

        self.page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.page.add_css_class("orbit-page")
        for side, value in (("top", 28), ("bottom", 28), ("start", 30), ("end", 30)):
            getattr(self.page, f"set_margin_{side}")(value)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        back = Gtk.Button(label="←  Hub")
        back.add_css_class("orbit-back")
        back.connect("clicked", lambda _b: self.window.show_page("home"))
        header.append(back)
        self.title = Gtk.Label(label=self.TITLES["search"])
        self.title.add_css_class("orbit-page-title")
        self.title.set_xalign(0)
        self.title.set_hexpand(True)
        header.append(self.title)
        self.page.append(header)

        self.results = ResultList(self.open_path)
        self.search = self.window.make_search("Search your home directory…", self.refresh, self.results)
        self.page.append(self.search)
        self.page.append(self.results.scroll)
        self.status = self.window.muted_label(wrap=True)
        self.page.append(self.status)
        self.page.append(self.window.muted_label("↑ ↓ select  ·  Enter open"))

    def widget(self):
        return self.page

    def open(self, mode: str = "search"):
        self.mode = mode
        self.title.set_text(self.TITLES.get(mode, "Files"))
        self.search.set_placeholder_text("Search your home directory…" if mode == "search" else "Filter…")
        self.search.set_text("")
        self.window.show_page("files")
        self.search.grab_focus()
        if mode == "search":
            self.ensure_index()
        self.refresh()

    def ensure_index(self):
        if self.indexing:
            return
        if self.index and time.monotonic() - self.index_time < self.INDEX_TTL_SECONDS:
            return
        self.indexing = True
        threading.Thread(target=self._index_worker, daemon=True).start()

    def _index_worker(self):
        results: list[str] = []
        try:
            for root, dirs, files in os.walk(Path.home(), followlinks=False):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in self.IGNORED_DIRS]
                results.extend(os.path.join(root, name) for name in dirs)
                results.extend(os.path.join(root, name) for name in files if not name.startswith("."))
                if len(results) >= self.INDEX_MAX_ITEMS:
                    break
            results.sort(key=str.casefold)
        except Exception as error:
            GLib.idle_add(self._index_failed, str(error))
            return
        GLib.idle_add(self._index_ready, results)

    def _index_failed(self, message: str):
        self.indexing = False
        self.status.set_text(f"Could not index files: {message}")
        return GLib.SOURCE_REMOVE

    def _index_ready(self, results: list[str]):
        self.index = results
        self.index_lower = [path.casefold() for path in results]
        self.index_blob = "\n".join(results)
        self.index_time = time.monotonic()
        self.indexing = False
        if self.mode == "search":
            self.refresh()
        return GLib.SOURCE_REMOVE

    def source(self) -> list[str]:
        if self.mode == "recent":
            return [p for p in self.state.data["recent_files"] if os.path.exists(p)]
        try:
            items = [p for p in Path.home().iterdir() if not p.name.startswith(".")]
        except OSError:
            return []
        items.sort(key=lambda p: (not p.is_dir(), p.name.casefold()))
        return [str(p) for p in items]

    def refresh(self):
        query = self.search.get_text().strip()
        self.generation += 1
        generation = self.generation

        if self.mode != "search":
            paths = self.source()
            terms = query.casefold().split()
            if terms:
                ranked = []
                for path in paths:
                    score = rank_text(terms, os.path.basename(path).casefold(), path.casefold())
                    if score is not None:
                        ranked.append((score, path))
                ranked.sort(key=lambda pair: -pair[0])
                paths = [path for _score, path in ranked]
            self.show_results(paths[: self.RESULT_LIMIT], generation, "Nothing here yet.")
            return

        if not query:
            self.results.set_rows([], self.row)
            if self.index:
                self.status.set_text(f"{len(self.index)} items indexed · Type to search")
            else:
                self.status.set_text("Indexing your home directory…")
            return

        if not self.index:
            self.status.set_text("Indexing your home directory…")
            return

        self.status.set_text("Searching…")
        threading.Thread(target=self._search_worker, args=(query, generation), daemon=True).start()

    def _search_worker(self, query: str, generation: int):
        try:
            if self.fzf_path:
                result = subprocess.run(
                    [self.fzf_path, "--filter", query, "--tiebreak=length"],
                    input=self.index_blob,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                matches = [line for line in result.stdout.splitlines() if line][: self.RESULT_LIMIT]
            else:
                terms = query.casefold().split()
                scored = []
                for path, low in zip(self.index, self.index_lower):
                    score = rank_text(terms, os.path.basename(low), low)
                    if score is not None:
                        scored.append((score, path))
                matches = [path for _score, path in heapq.nlargest(self.RESULT_LIMIT, scored)]
        except Exception as error:
            GLib.idle_add(self._search_failed, str(error), generation)
            return
        GLib.idle_add(self.show_results, matches, generation)

    def _search_failed(self, message: str, generation: int):
        if generation == self.generation:
            self.status.set_text(f"File search error: {message}")
        return GLib.SOURCE_REMOVE

    def show_results(self, matches, generation, empty_message="No matching files."):
        if generation != self.generation:
            return GLib.SOURCE_REMOVE
        self.results.set_rows(matches, self.row)
        self.status.set_text(f"{len(matches)} result(s) · Enter to open" if matches else empty_message)
        return GLib.SOURCE_REMOVE

    def row(self, path: str):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for side, value in (("top", 8), ("bottom", 8), ("start", 12), ("end", 12)):
            getattr(content, f"set_margin_{side}")(value)
        name = Gtk.Label(label=os.path.basename(path) or path)
        name.add_css_class("orbit-file-name")
        name.set_xalign(0)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        location = Gtk.Label(label=shorten_home(path))
        location.add_css_class("orbit-file-path")
        location.set_xalign(0)
        location.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        content.append(name)
        content.append(location)
        return content

    def open_path(self, path: str):
        uri = Gio.File.new_for_path(path).get_uri()
        context = self.window.get_display().get_app_launch_context()
        try:
            launched = Gio.AppInfo.launch_default_for_uri(uri, context)
        except GLib.Error as error:
            self.status.set_text(f"Could not open file: {error.message}")
            return
        if not launched:
            self.status.set_text("No default application could open that file.")
            return
        self.state.push_recent("recent_files", path)
        self.window.close()
