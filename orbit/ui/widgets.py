from __future__ import annotations

from typing import Callable

from gi.repository import Gtk


class ResultList:
    def __init__(self, on_activate: Callable[[object], None]) -> None:
        self.on_activate = on_activate
        self.rows: list[Gtk.ListBoxRow] = []
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.set_activate_on_single_click(True)
        self.listbox.connect("row-activated", self._activated)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_vexpand(True)
        self.scroll.set_child(self.listbox)

    def _activated(self, _box: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        self.on_activate(row.item)

    def set_rows(self, items, build_content) -> None:
        child = self.listbox.get_first_child()
        while child is not None:
            following = child.get_next_sibling()
            self.listbox.remove(child)
            child = following

        self.rows = []
        for item in items:
            row = Gtk.ListBoxRow()
            row.item = item
            row.set_child(build_content(item))
            self.listbox.append(row)
            self.rows.append(row)

        if self.rows:
            self.listbox.select_row(self.rows[0])
        self.scroll.get_vadjustment().set_value(0)

    def selected_item(self):
        row = self.listbox.get_selected_row()
        return row.item if row is not None else None

    def select_item(self, item) -> None:
        for row in self.rows:
            if row.item is item:
                self.listbox.select_row(row)
                return

    def move(self, delta: int) -> None:
        if not self.rows:
            return
        current = self.listbox.get_selected_row()
        index = self.rows.index(current) if current in self.rows else -1
        index = max(0, min(len(self.rows) - 1, index + delta))
        row = self.rows[index]
        self.listbox.select_row(row)

    def activate_selected(self) -> None:
        item = self.selected_item()
        if item is None and self.rows:
            item = self.rows[0].item
        if item is not None:
            self.on_activate(item)
