from __future__ import annotations

import os

from gi.repository import Gio, GLib, Gtk


class PowerPage:
    def __init__(self, window):
        self.window = window
        self.pending_action = None

        self.page = self._build_power()
        self.confirm_page = self._build_confirm()

    def widget(self):
        return self.page

    def confirm_widget(self):
        return self.confirm_page

    def _build_power(self):
        page = self.window.page_shell("Power Menu")
        page.set_spacing(18)
        page.append(self.window.muted_label(
            "Session and system power controls. Destructive actions ask for confirmation.",
            wrap=True,
        ))

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.add_css_class("orbit-info-card")
        self.status = self.window.muted_label("Ready.", wrap=True)
        card.append(self.status)

        for label, handler, dangerous in (
            ("🔒  Lock session", self.lock_session, False),
            ("⇥  Log out", self.ask_logout, False),
            ("↻  Restart", self.ask_restart, False),
            ("⏻  Shut down", self.ask_shutdown, True),
        ):
            button = Gtk.Button(label=label)
            button.add_css_class("orbit-power-action")
            if dangerous:
                button.add_css_class("orbit-power-danger")
            button.connect("clicked", lambda _b, handler=handler: handler())
            card.append(button)
        page.append(card)
        return page

    def _build_confirm(self):
        page = self.window.page_shell("Confirm")
        page.set_spacing(18)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        card.add_css_class("orbit-info-card")
        self.question = Gtk.Label()
        self.question.add_css_class("orbit-page-title")
        self.question.set_xalign(0)
        card.append(self.question)
        self.detail = self.window.muted_label(wrap=True)
        card.append(self.detail)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        buttons.set_homogeneous(True)
        cancel = Gtk.Button(label="Cancel")
        cancel.add_css_class("orbit-power-action")
        cancel.connect("clicked", lambda _b: self.window.show_page("power"))
        buttons.append(cancel)
        self.accept = Gtk.Button()
        self.accept.add_css_class("orbit-power-action")
        self.accept.add_css_class("orbit-power-danger")
        self.accept.connect("clicked", self.accept_confirmation)
        buttons.append(self.accept)
        card.append(buttons)
        page.append(card)
        return page

    def confirm(self, title, message, action):
        self.pending_action = action
        self.question.set_text(f"{title}?")
        self.detail.set_text(message)
        self.accept.set_label(title)
        self.window.show_page("confirm")

    def accept_confirmation(self, _button):
        action, self.pending_action = self.pending_action, None
        self.window.show_page("power")
        if action is not None:
            action()

    def ask_logout(self):
        self.confirm("Log out", "This will end your current desktop session.", self.logout)

    def ask_restart(self):
        self.confirm("Restart", "This will reboot the computer.", self.restart)

    def ask_shutdown(self):
        self.confirm("Shut down", "This will power off the computer.", self.shutdown)

    def run_command(self, argv, description):
        try:
            process = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as error:
            self.status.set_text(f"Could not {description}: {error.message}")
            return
        process.communicate_utf8_async(None, None, self._command_done, description)

    def _command_done(self, process, result, description):
        try:
            _ok, _stdout, stderr = process.communicate_utf8_finish(result)
        except GLib.Error as error:
            self.status.set_text(f"Could not {description}: {error.message}")
            return
        if process.get_exit_status() != 0:
            detail = (stderr or "").strip()
            self.status.set_text(f"Could not {description}." + (f" {detail}" if detail else ""))
        else:
            self.status.set_text(f"Requested: {description}.")

    def lock_session(self):
        self.run_command(["loginctl", "lock-session"], "lock the session")

    def logout(self):
        sid = os.environ.get("XDG_SESSION_ID")
        if sid:
            self.run_command(["loginctl", "terminate-session", sid], "log out")
        else:
            self.run_command(["loginctl", "terminate-user", str(os.getuid())], "log out")

    def restart(self):
        self.run_command(["systemctl", "reboot"], "restart the computer")

    def shutdown(self):
        self.run_command(["systemctl", "poweroff"], "shut down the computer")
