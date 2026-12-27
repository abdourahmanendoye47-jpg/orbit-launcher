from __future__ import annotations

import math

from gi.repository import GLib, Gtk

from .layout import LayoutEngine
from .theme import hex_to_rgb


def ease_out_cubic(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 1.0 - (1.0 - value) ** 3


class HubView:
    HUB_SIZE = 154
    NODE_W, NODE_H = 150, 64
    CHILD_W, CHILD_H = 110, 38
    ANIMATION_SECONDS = 0.26
    LEAVE_DELAY_MS = 120

    def __init__(self, window, config, layout):
        self.window = window
        self.config = config
        self.theme = config.theme
        self.layout = LayoutEngine(layout, config.width, config.height)
        self.layout_config = layout
        self.values = {menu.key: 0.0 for menu in config.menus}
        self.targets = {menu.key: 0.0 for menu in config.menus}
        self.pre_compact_targets = dict(self.targets)
        self.compact = False
        self.menu_buttons: dict[str, Gtk.Button] = {}
        self.child_buttons: dict[str, list[Gtk.Button]] = {}
        self.leave_ids: dict[str, int] = {}
        self.tick_id = 0
        self.last_frame = None
        self.orbit_running = self.layout.engine == "orbit"

        self.canvas = Gtk.Fixed()
        self.canvas.add_css_class("orbit-home")
        self.canvas.set_size_request(config.width, config.height)

        self.lines = Gtk.DrawingArea()
        self.lines.set_content_width(config.width)
        self.lines.set_content_height(config.height)
        self.lines.set_draw_func(self.draw)
        self.canvas.put(self.lines, 0, 0)

        eyebrow = Gtk.Label(label=config.name.upper())
        eyebrow.add_css_class("orbit-eyebrow")
        self.canvas.put(eyebrow, (config.width - 200) / 2, 8)

        for menu in config.menus:
            self._add_menu(menu)

        self.hub = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.hub.add_css_class("orbit-hub")
        self.hub.set_size_request(self.HUB_SIZE, self.HUB_SIZE)
        symbol = Gtk.Label(label="◎")
        symbol.add_css_class("orbit-hub-symbol")
        title = Gtk.Label(label="ORBIT")
        title.add_css_class("orbit-hub-title")
        self.hub.append(symbol)
        self.hub.append(title)
        self.canvas.put(self.hub, 0, 0)
        self._place_hub()

        hint = Gtk.Label(label="HOVER TO EXPLORE  ·  ESC TO CLOSE")
        hint.add_css_class("orbit-muted")
        self.canvas.put(hint, (config.width - 260) / 2, config.height - 90)

        if self.orbit_running:
            self.start_tick()

    def widget(self):
        return self.canvas

    def _place_hub(self):
        hx, hy = self.layout.hub_center(self.HUB_SIZE)
        self.canvas.move(self.hub, hx - self.HUB_SIZE / 2, hy - self.HUB_SIZE / 2)

    def _watch_hover(self, widget, key):
        motion = Gtk.EventControllerMotion()
        motion.connect("enter", lambda *_: self.set_target(key, 1.0))
        motion.connect("leave", lambda *_: self.delay_collapse(key))
        widget.add_controller(motion)

    def _add_menu(self, menu):
        button = Gtk.Button(label=menu.label)
        button.add_css_class("orbit-node")
        button.set_size_request(self.NODE_W, self.NODE_H)
        button.connect("clicked", lambda _b, key=menu.key: self.window.activate_menu(key))
        self._watch_hover(button, menu.key)
        self.canvas.put(button, 0, 0)
        self.menu_buttons[menu.key] = button

        children = []
        for submenu in menu.submenus:
            child = Gtk.Button(label=submenu.label)
            child.add_css_class("orbit-child-node")
            child.set_size_request(self.CHILD_W, self.CHILD_H)
            child.set_opacity(0)
            child.set_can_target(False)
            child.set_can_focus(False)
            child.connect("clicked", lambda _b, action=submenu.action: self.window.activate_action(action))
            self._watch_hover(child, menu.key)
            self.canvas.put(child, 0, 0)
            children.append(child)
        self.child_buttons[menu.key] = children
        self._place_menu(menu)
        self.place_children(menu.key)

    def _menu_center(self, menu):
        index = next(i for i, item in enumerate(self.config.menus) if item.key == menu.key)
        return self.layout.menu_center(
            menu,
            index,
            len(self.config.menus),
            self.HUB_SIZE,
            self.NODE_W,
            self.NODE_H,
        )

    def _place_menu(self, menu):
        cx, cy = self._menu_center(menu)
        button = self.menu_buttons[menu.key]
        self.canvas.move(button, cx - self.NODE_W / 2, cy - self.NODE_H / 2)

    def set_target(self, key, target):
        if key in self.leave_ids:
            GLib.source_remove(self.leave_ids.pop(key))
        if self.compact:
            return
        self.targets[key] = target
        if target > 0:
            for other in self.targets:
                if other != key:
                    self.targets[other] = 0.0
        self.start_tick()

    def delay_collapse(self, key):
        if key in self.leave_ids:
            GLib.source_remove(self.leave_ids[key])
        self.leave_ids[key] = GLib.timeout_add(self.LEAVE_DELAY_MS, self._collapse, key)

    def _collapse(self, key):
        self.leave_ids.pop(key, None)
        if not self.compact:
            self.targets[key] = 0.0
            self.start_tick()
        return GLib.SOURCE_REMOVE

    def set_compact(self, active: bool):
        if not self.layout_config.compact_enabled:
            return
        if active == self.compact:
            return
        if active:
            self.pre_compact_targets = dict(self.targets)
            self.compact = True
            for key in self.targets:
                self.targets[key] = 0.0
            self.start_tick()
        else:
            self.compact = False
            self.targets = dict(self.pre_compact_targets)
            self.start_tick()

    def collapse_all(self):
        for source_id in self.leave_ids.values():
            GLib.source_remove(source_id)
        self.leave_ids.clear()
        self.compact = False
        for key in self.targets:
            self.targets[key] = 0.0
            self.values[key] = 0.0
            self.place_children(key)
        self._place_hub()
        for menu in self.config.menus:
            self._place_menu(menu)
        self.lines.queue_draw()

    def start_tick(self):
        if not self.tick_id:
            self.last_frame = None
            self.tick_id = self.lines.add_tick_callback(self.on_tick)

    def on_tick(self, _widget, clock):
        now = clock.get_frame_time()
        elapsed = 0.0 if self.last_frame is None else (now - self.last_frame) / 1_000_000
        self.last_frame = now
        step = min(1.0, elapsed / self.ANIMATION_SECONDS) if elapsed else 0.1
        busy = False

        if self.orbit_running and elapsed:
            self.layout.phase = (self.layout.phase + self.layout_config.angular_velocity * elapsed) % 360.0
            busy = True
            self._place_hub()

        for menu in self.config.menus:
            key = menu.key
            value = self.values[key]
            target = self.targets[key]
            if value != target:
                value = min(value + step, target) if value < target else max(value - step, target)
                self.values[key] = value
                busy = True
            self._place_menu(menu)
            self.place_children(key)

        self.lines.queue_draw()
        if busy:
            return GLib.SOURCE_CONTINUE
        self.tick_id = 0
        return GLib.SOURCE_REMOVE

    def place_children(self, key):
        menu_index = next(i for i, item in enumerate(self.config.menus) if item.key == key)
        menu = self.config.menus[menu_index]
        children = self.child_buttons[key]
        progress = ease_out_cubic(self.values[key])
        compact = self.compact
        total = len(children)

        for index, child in enumerate(children):
            cx, cy = self.layout.child_center(
                menu,
                menu_index,
                len(self.config.menus),
                index,
                total,
                self.HUB_SIZE,
                self.NODE_W,
                self.NODE_H,
                self.CHILD_W,
                self.CHILD_H,
                progress,
                compact,
            )
            child.set_opacity(progress)
            child.set_can_target(progress > 0.3 and not compact)
            child.set_can_focus(progress > 0.3 and not compact)
            self.canvas.move(child, cx - self.CHILD_W / 2, cy - self.CHILD_H / 2)

    def draw(self, _area, cr, _width, _height):
        center_x, center_y = self.layout.hub_center(self.HUB_SIZE)
        r, g, b = hex_to_rgb(self.theme.connector)
        cr.set_line_width(self.theme.connector_width)
        cr.set_source_rgba(r / 255, g / 255, b / 255, self.theme.connector_opacity)

        for index, menu in enumerate(self.config.menus):
            x, y = self._menu_center(menu)
            cr.move_to(center_x, center_y)
            cr.line_to(x, y)
        cr.stroke()

        for index, menu in enumerate(self.config.menus):
            amount = ease_out_cubic(self.values[menu.key])
            if amount <= 0:
                continue
            menu_cx, menu_cy = self._menu_center(menu)
            r, g, b = hex_to_rgb(self.theme.child_connector)
            cr.set_line_width(self.theme.child_connector_width)
            cr.set_source_rgba(
                r / 255,
                g / 255,
                b / 255,
                self.theme.child_connector_opacity * amount,
            )
            for child_index in range(len(menu.submenus)):
                ex, ey = self.layout.child_center(
                    menu,
                    index,
                    len(self.config.menus),
                    child_index,
                    len(menu.submenus),
                    self.HUB_SIZE,
                    self.NODE_W,
                    self.NODE_H,
                    self.CHILD_W,
                    self.CHILD_H,
                    amount,
                    self.compact,
                )
                cr.move_to(menu_cx, menu_cy)
                cr.line_to(ex, ey)
            cr.stroke()
