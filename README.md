# Orbit Launcher 1.1.1-dev (bêta version)

Orbit is a standalone, spatial Linux launcher built with Python and GTK4.

It is designed around a configurable spatial UI rather than a traditional list-only launcher. The current default presentation is a radial hub with three branches: **Apps**, **Files**, and **Power**.

## Highlights

- Circular hub with animated branches and submenu connectors
- Configurable layout engine (`radial`, `orbit`, `tree`)
- Compact mode: hold `Ctrl` to collapse submenu nodes onto the hub
- Apps: XDG application discovery, fuzzy search, recent apps, favorites
- Files: home-directory indexing, `fzf` search with a pure-Python fallback, recent files
- Power: lock, logout, restart, and shutdown with confirmation
- Optional Wayland overlay integration through `gtk4-layer-shell`
- Renderer manager with automatic OpenGL → llvmpipe → Cairo fallback
- Normal and verbose renderer diagnostics
- External configuration for launcher behavior and theme semantics
- External GTK CSS for appearance
- Test suite for configuration parsing, layouts, themes, and renderer selection

## Project philosophy

Orbit separates three concerns:

```text
config/orbit.config  -> WHAT Orbit exposes
config/orbit.layout  -> HOW Orbit is arranged and behaves in space
config/style.css     -> HOW Orbit is painted
```

This separation is intentional: users should be able to redesign Orbit without rewriting its core.

## Requirements

- Python 3.11+
- GTK4
- PyGObject
- A Wayland session is recommended for the overlay mode
- `fzf` is optional; Files has a Python search fallback
- `gtk4-layer-shell` is optional; Orbit falls back to a normal GTK window when unavailable

See [`docs/installation.md`](docs/installation.md) for platform-specific setup notes.

## Run from the source tree

```bash
cd orbit-launcher-1.1.1-dev
python3 run_orbit.py
```

Renderer modes can be selected explicitly:

```bash
python3 run_orbit.py --renderer auto
python3 run_orbit.py --renderer opengl
python3 run_orbit.py --renderer software
python3 run_orbit.py --renderer cairo
```

Detailed renderer diagnostics:

```bash
python3 run_orbit.py --verbose
```

The default `auto` mode probes OpenGL first, then software OpenGL (llvmpipe), then Cairo.

## Install the command locally

For a development checkout, the project exposes the `orbit-launcher` console script:

```bash
python3 -m pip install --user -e .
```

Then:

```bash
orbit-launcher
```

Whether PyGObject/GTK4 are available through pip depends on the distribution. On Debian/Arch, the recommended approach is to install GTK/PyGObject through the distribution packages and use the source-tree launcher for development.

## Configuration

Orbit reads these files from `config/` by default:

```text
config/
├── orbit.config
├── orbit.layout
└── style.css
```

You can pass another `orbit.config` path to `run_orbit.py`:

```bash
python3 run_orbit.py /path/to/orbit.config
```

The matching `orbit.layout` and `style.css` are resolved from the same configuration directory.

See:

- [`docs/configuration.md`](docs/configuration.md)
- [`docs/layouts.md`](docs/layouts.md)
- [`docs/themes.md`](docs/themes.md)

## Controls

On the hub:

- Hover a main menu to expand its submenu
- `Ctrl` collapses submenu nodes onto the hub while held, when enabled
- `Esc` closes the launcher
- Clicking a main node opens its page
- Clicking a submenu triggers its configured action

On Apps and Files pages:

- `Up` / `Down` move the selection
- `Enter` activates the selection
- Apps: `Ctrl+D` toggles a favorite
- `Esc` returns to the hub, then closes the launcher

## Development checks

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile $(find orbit -name '*.py' -print) run_orbit.py
```

## Documentation map

```text
docs/
├── architecture.md   # project structure and responsibilities
├── configuration.md  # orbit.config reference
├── installation.md   # dependencies and local setup
├── layouts.md        # orbit.layout and layout engines
├── themes.md         # theme semantics + style.css
├── troubleshooting.md # graphics, Wayland, fzf, and runtime issues
└── development.md    # testing, coding, and release workflow
```

## Status

This branch is a development build. The architecture and UX are actively being polished before a stable 1.x release.
