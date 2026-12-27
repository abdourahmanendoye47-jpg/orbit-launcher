# Themes

Orbit separates **semantic theme values** from **GTK presentation rules**.

There are two files involved:

```text
orbit.config  -> semantic values
style.css     -> GTK rendering
```

## Theme semantics

The `[theme]` table in `orbit.config` is consumed by Orbit's Python theme layer and CSS loader.

Example Cyber Blue palette:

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

## CSS

`config/style.css` controls widget appearance: hub, main nodes, child nodes, search fields, list rows, power buttons, typography, and related states.

A useful rule of thumb:

```text
orbit.config -> color meaning
style.css   -> widget appearance
HubView     -> connector geometry and Cairo drawing
```

The connector colors are not CSS-only because the hub draws them directly through Cairo. They therefore come from `orbit.config` and the typed theme model as well.

## Creating a new theme

1. Copy `config/orbit.config` to a working configuration.
2. Change the `[theme]` values.
3. Adjust `config/style.css` only where widget-specific treatment needs to change.
4. Launch with the alternate config path.

Example:

```bash
python3 run_orbit.py ~/orbit-themes/cyber-gold/orbit.config
```

The matching `orbit.layout` and `style.css` are resolved from the same configuration directory.

## Theme design guidance

Prefer a small semantic palette and reuse it. A theme becomes easier to maintain when:

- `accent` means "primary active color"
- `accent_secondary` means "secondary highlight"
- `panel` means "opaque surface"
- `background` means "page background"
- `hover` means "interactive hover surface"
- `danger` means "destructive action"

This keeps visual behavior coherent across layouts.
