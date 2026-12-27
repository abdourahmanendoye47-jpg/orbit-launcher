# Orbit Launcher 1.1.0-dev

A standalone spatial Linux launcher built with Python + GTK4.

## Included

- Circular hub with animated Apps / Files / Power branches
- **External `config/orbit.layout` layout engine**
- Layout engines: `radial`, `orbit`, `tree`, `compact`
- Hold **Ctrl** on the hub to collapse submenu nodes onto the hub (configurable)
- Apps: XDG application discovery, fuzzy search, recents, favorites
- Files: home-directory index, fzf search with Python fallback, recents
- Power: lock, logout, restart, shutdown with confirmation
- Wayland overlay support through optional gtk4-layer-shell
- Renderer manager: automatic OpenGL -> llvmpipe -> Cairo fallback
- `--verbose` renderer diagnostics
- External `config/orbit.config` for menus, actions, commands and theme semantics
- External `config/style.css` for widget appearance

## Configuration layers

```text
orbit.config  -> what Orbit exposes (menus, actions, commands, theme values)
orbit.layout  -> how Orbit is arranged and behaves in space
style.css     -> how Orbit is painted
```

### Change the layout

Edit `config/orbit.layout`:

```toml
[layout]
engine = "radial"  # radial | orbit | tree
```

Try:

```toml
engine = "orbit"
```

for continuously rotating top-level menus, or:

```toml
engine = "tree"
tree_direction = "right"
```

for a file-tree-like arrangement.

### Compact interaction

```toml
[layout]
compact_enabled = true
compact_modifier = "CTRL"
compact_behavior = "hub"
```

Holding Ctrl while Orbit is on the hub retracts the submenu nodes toward the hub. Release Ctrl to restore the previous expansion state.

## Run

```bash
python3 run_orbit.py
```

Renderer diagnostics:

```bash
python3 run_orbit.py --verbose
```

## Development checks

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile $(find orbit -name '*.py' -print) run_orbit.py
```
