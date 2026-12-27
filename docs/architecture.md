# Orbit architecture

Orbit is intentionally split into small layers so that UI changes do not require rewriting the launcher core.

## High-level structure

```text
                     +----------------+
                     |  orbit.config  |
                     +-------+--------+
                             |
                             v
                     +---------------+
                     |    parser.py  |
                     +-------+-------+
                             |
            +----------------+----------------+
            |                |                |
            v                v                v
        menu config      theme config     commands
            |                |                |
            +--------+-------+----------------+
                     |
                     v
                 OrbitWindow
                     |
          +----------+----------+
          |          |          |
          v          v          v
        Apps       Files       Power
          |
          +----------+----------+
                     |
                     v
                 HubView
                     |
              LayoutEngine
                     |
              Cairo connectors
```

## Module responsibilities

### `orbit/main.py`

Owns the GTK application window, page stack, global key handling, optional Wayland layer-shell setup, and the bridge between menu actions and the rest of the application.

It should remain an orchestration layer. Feature-heavy logic belongs in the feature modules below.

### `orbit/parser.py`

Loads and validates TOML files. It is deliberately separate from the UI so the configuration format can evolve without rewriting widgets.

### `orbit/config.py`

Turns parsed TOML mappings into typed configuration objects: launcher settings, menus, actions, commands, and theme semantics.

### `orbit/core/renderer.py`

Selects the GTK/GSK renderer before GTK is initialized. It supports explicit modes and automatic probing.

### `orbit/core/search.py`

Contains search/ranking helpers shared by Apps and Files.

### `orbit/core/state.py`

Persists recent items and favorites under the user's XDG state directory.

### `orbit/menus/apps.py`

XDG application discovery, fuzzy app search, recents, favorites, and launch behavior.

### `orbit/menus/files.py`

File indexing, `fzf`-backed search, Python fallback search, recent files, and opening files with their default application.

### `orbit/menus/power.py`

Session and power actions with confirmation for destructive actions.

### `orbit/ui/layout.py`

Pure geometry logic. It computes menu and submenu positions without owning GTK widgets. This is the key boundary that lets Orbit support multiple spatial layouts.

### `orbit/ui/hub.py`

GTK presentation of the hub: hover interaction, animation timing, node placement, connectors, compact mode, and Cairo drawing.

### `orbit/ui/theme.py`

Theme conversion helpers used by the drawing layer.

### `orbit/ui/style.py`

Loads `style.css` and injects theme semantics into GTK CSS.

### `orbit/ui/widgets.py`

Reusable list/search widgets used by pages.

## Design rule

Keep these concerns separate:

```text
Configuration  -> data
Layout         -> geometry
Theme          -> presentation
Hub            -> interaction + animation
Menus          -> domain actions
Renderer       -> graphics backend choice
```

When adding a feature, place it in the narrowest layer that owns it.
