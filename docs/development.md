# Development guide

## Development loop

Orbit is intended to be developed directly from the source tree.

```bash
python3 run_orbit.py
```

For renderer debugging:

```bash
python3 run_orbit.py --verbose
```

## Tests

Run all unit tests:

```bash
python3 -m unittest discover -s tests -v
```

Compile all Python modules:

```bash
python3 -m py_compile $(find orbit -name '*.py' -print) run_orbit.py
```

## What the tests cover

- parser acceptance/rejection
- layout normalization and geometry
- theme configuration
- renderer mode selection and overrides

GTK/Wayland rendering itself remains an environment-dependent integration concern and should be tested on the target desktop/compositor as well.

## Adding a new layout

Start in `orbit/ui/layout.py`.

The layout engine should compute coordinates without creating GTK widgets. Add the new engine name to `VALID_LAYOUTS`, then implement its top-level and child geometry.

The UI layer should continue to treat layout geometry as data.

Then add focused tests in `tests/test_layout.py`.

## Adding a new menu action

Prefer a symbolic action such as:

```text
apps.some_action
files.some_action
power.some_action
```

Then dispatch it centrally in `OrbitWindow.activate_action()` or in the owning menu module. Avoid embedding arbitrary shell execution directly in TOML configuration.

## Adding theme values

1. Add a semantic value to `[theme]` in `orbit.config`.
2. Add its typed field/default in `ThemeConfig`.
3. Add it to the CSS variable substitution path if widgets need it.
4. Use it in Cairo drawing if connector geometry needs it.
5. Add or update tests.

## Release discipline

Before a tagged release:

1. Run the full test suite.
2. Compile all Python modules.
3. Test `auto`, `software`, and `cairo` renderer modes where applicable.
4. Test Wayland overlay and the fallback window mode.
5. Test Apps, Files, and Power with keyboard navigation.
6. Verify the default theme and at least one alternate theme.
7. Remove `__pycache__` and temporary build artifacts from source archives.
8. Update the changelog and version string together.

## Code style

Prefer small modules with a single responsibility. Keep rendering, geometry, configuration, state, and domain actions separated.
