# Installation and setup

## Recommended development setup

Orbit is a GTK4 application. The easiest setup on a Linux distribution is to use the distribution packages for GTK4, PyGObject, and optional native helpers, then run Orbit from the source tree.

### Arch Linux

Install the runtime pieces using your distribution's package manager. At minimum you need Python, GTK4, and PyGObject/GObject introspection packages. Optional packages provide `fzf` and `gtk4-layer-shell`.

Example package set (package names can vary across Arch-based systems):

```bash
sudo pacman -S python gtk4 python-gobject fzf
```

For Wayland overlay support, also install the Arch package that provides GTK4 Layer Shell and its introspection typelib when available on your system.

### Debian

Use the distribution packages for Python, GTK4, PyGObject, GObject introspection, and optional `fzf` / GTK4 Layer Shell support.

The exact package names can differ between Debian releases, so prefer `apt search` for the GTK4 Layer Shell typelib if it is not already available in your configured repositories.

## Verify the Python environment

```bash
python3 --version
python3 -c 'import gi; gi.require_version("Gtk", "4.0"); from gi.repository import Gtk; print(Gtk.get_major_version(), Gtk.get_minor_version())'
```

## Run Orbit

From the project directory:

```bash
python3 run_orbit.py
```

If your graphics stack has trouble with GTK's OpenGL renderer, try:

```bash
python3 run_orbit.py --renderer software
```

or:

```bash
python3 run_orbit.py --renderer cairo
```

## Wayland overlay

Orbit can use `gtk4-layer-shell` when it is installed and supported by the compositor. If it is missing, Orbit falls back to a normal undecorated GTK window.

To temporarily disable the layer-shell path:

```bash
CIRCULAR_LAUNCHER_NO_LAYER=1 python3 run_orbit.py
```

## Installing the development command

The project declares a console script in `pyproject.toml`:

```bash
python3 -m pip install --user -e .
```

This provides:

```bash
orbit-launcher
```

For reproducible distro integration, a future release can ship a native package instead of relying on a user-local editable install.
