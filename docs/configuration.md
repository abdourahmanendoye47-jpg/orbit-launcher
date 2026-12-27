# Configuration reference

Orbit uses `config/orbit.config` as its main semantic configuration file.

It answers the question:

> **What does Orbit expose?**

## Launcher

```toml
[launcher]
name = "Orbit Launcher"
application_id = "org.orbit.Launcher"
width = 640
height = 640
```

`application_id` should use a reverse-DNS style identifier if Orbit is distributed as an installed application.

## Menus

Each top-level menu declares a label, a semantic position, a submenu radius, and its child actions.

```toml
[menus.apps]
label = "APPS"
position = "top"
radius = 76

[menus.apps.submenus.search]
label = "SEARCH"
action = "apps.all"
```

Actions are symbolic. The UI dispatches them through `OrbitWindow.activate_action()` rather than executing arbitrary shell strings directly.

### Current action namespaces

```text
apps.all
apps.recent
apps.favorites

files.search
files.recent
files.home

power.lock
power.logout
power.shutdown
```

## Commands

The current config also contains named command values:

```toml
[commands]
terminal = "kitty"
browser = "firefox"
editor = "code"
```

These are reserved for configured integrations. App discovery itself still uses the desktop application database exposed by Gio/XDG rather than a hard-coded command list.

## Theme semantics

Theme values live in `orbit.config` so Python drawing code and GTK CSS can use the same semantic palette.

```toml
[theme]
name = "Cyber Blue"
accent = "#19BFFF"
accent_secondary = "#67E8FF"
background = "#050812"
panel = "#0C1729"
text = "#EAF7FF"
muted = "#7F9BB5"
border = "#163A5C"
hover = "#102A46"
danger = "#FF4F7B"
connector = "#19BFFF"
connector_opacity = 0.48
child_connector = "#67E8FF"
child_connector_opacity = 0.65
connector_width = 2.0
child_connector_width = 1.5
```

## Renderer

```toml
[renderer]
mode = "auto"
verbose = false
```

Valid modes:

```text
auto
opengl
software
cairo
```

`auto` is recommended. CLI flags override the configured renderer for the current launch.

## Configuration precedence

For renderer mode:

```text
CLI --renderer
      ↓
orbit.config [renderer].mode
      ↓
auto probing / environment
```

For verbosity:

```text
--verbose / -v
      OR
[renderer].verbose = true
```

## Keeping configuration portable

Do not put distro-specific absolute paths in `orbit.config` unless the configuration is intentionally machine-specific. Prefer semantic actions and XDG-discovered applications.
