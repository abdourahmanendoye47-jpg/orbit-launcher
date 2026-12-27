# Troubleshooting

## Orbit starts only with `GSK_RENDERER=cairo`

Do not assume the launcher itself is broken. GTK4 may be unable to create a usable OpenGL renderer with the current graphics stack.

Try Orbit's built-in software renderer:

```bash
python3 run_orbit.py --renderer software
```

Or force Cairo:

```bash
python3 run_orbit.py --renderer cairo
```

For a full diagnostic report:

```bash
python3 run_orbit.py --renderer auto --verbose
```

The renderer manager probes hardware OpenGL first, then software OpenGL/llvmpipe, and finally Cairo.

## Inspecting OpenGL/EGL outside Orbit

Mesa's `eglinfo` can show whether EGL is available on the current Wayland session:

```bash
eglinfo -B
```

If the hardware renderer is missing but `llvmpipe` is present, Orbit can still use software OpenGL.

## Vulkan is unavailable

Orbit does not require Vulkan. A missing or unsupported Vulkan driver does not prevent Orbit from using OpenGL/llvmpipe or Cairo.

## Wayland overlay is not used

Orbit treats GTK4 Layer Shell as optional. Check that:

1. the GObject typelib is installed,
2. the layer-shell shared library is installed,
3. the compositor supports the protocol,
4. `CIRCULAR_LAUNCHER_NO_LAYER` is not set.

Force the fallback window mode for testing:

```bash
CIRCULAR_LAUNCHER_NO_LAYER=1 python3 run_orbit.py
```

## `fzf` is missing

Files has a pure-Python fallback search path. Install `fzf` for faster CLI-backed matching, but Orbit remains usable without it.

## Python/GTK import warning

Orbit explicitly requests GTK4 and GDK4 before importing them:

```python
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
```

If you see a warning about another GTK/GDK version, check that your environment is not mixing incompatible GObject typelibs.

## Logs from other applications appear in the terminal

Orbit itself does not own logs emitted by unrelated applications such as Electron apps. When debugging Orbit, launch it directly and inspect the lines prefixed with `[Orbit]`.
