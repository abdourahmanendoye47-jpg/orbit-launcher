# Layouts and spatial behavior

`config/orbit.layout` answers the question:

> **How does Orbit exist in space?**

The layout engine owns geometry, not colors or application logic.

## Basic configuration

```toml
[layout]
engine = "radial"
anchor = "center"
margin = 60
radius = 185
start_angle = -90
angular_velocity = 24.0
```

## `radial`

The default layout. Top-level menus are arranged around the hub using fixed sector angles. Submenus fan away from the hub.

Use when you want the classic Orbit presentation: **hub + three connected branches**.

```toml
[layout]
engine = "radial"
```

## `orbit`

Top-level menus move around the hub using `angular_velocity`.

```toml
[layout]
engine = "orbit"
radius = 185
start_angle = -90
angular_velocity = 24.0
```

`angular_velocity` is measured in degrees per second.

## `tree`

Top-level menus form a tree-like horizontal or vertical structure. The current implementation exposes `tree_direction` and indentation/gap settings.

```toml
[layout]
engine = "tree"
tree_direction = "right"
tree_indent = 165
tree_gap = 104
tree_child_indent = 135
tree_child_gap = 52
```

Valid directions are currently `left` and `right`.

## Compact mode

Compact mode temporarily collapses submenu nodes onto the hub.

```toml
[layout]
compact_enabled = true
compact_modifier = "CTRL"
compact_behavior = "hub"
```

When enabled, holding `Ctrl` while the hub page is active collapses the expanded submenu nodes. Releasing `Ctrl` restores their previous targets.

This is deliberately a behavior setting rather than a theme setting.

## Animation tuning

```toml
[layout]
animation_seconds = 0.26
leave_delay_ms = 120
child_stagger = 0.08
```

- `animation_seconds`: main expansion/retraction duration
- `leave_delay_ms`: grace period before a hovered branch collapses
- `child_stagger`: delay between submenu child animations

### Design principle

Animations should explain spatial state changes rather than exist purely as decoration.
