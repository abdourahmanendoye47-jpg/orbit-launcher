import tempfile
import unittest
from pathlib import Path

from orbit.config import LauncherConfig, ThemeConfig
from orbit.ui.theme import css_tokens, render_css


class ThemeTests(unittest.TestCase):
    def test_theme_loads(self):
        config = LauncherConfig.from_file(Path(__file__).resolve().parents[1] / "config" / "orbit.config")
        self.assertEqual(config.theme.name, "Cyber Blue")
        self.assertEqual(config.theme.accent, "#19BFFF")
        self.assertAlmostEqual(config.theme.connector_opacity, 0.48)

    def test_invalid_color_falls_back(self):
        theme = ThemeConfig.from_mapping({"accent": "not-a-color"})
        self.assertEqual(theme.accent, "#19BFFF")

    def test_css_tokens_are_replaced(self):
        theme = ThemeConfig.from_mapping({"accent": "#112233"})
        tokens = css_tokens(theme)
        self.assertEqual(tokens["@ORBIT_ACCENT@"], "#112233")
        with tempfile.TemporaryDirectory() as tmp:
            css_path = Path(tmp) / "style.css"
            css_path.write_text(".x { color: @ORBIT_ACCENT@; box-shadow: 0 0 4px @ORBIT_ACCENT_GLOW@; }", encoding="utf-8")
            rendered = render_css(css_path, theme)
            self.assertNotIn("@ORBIT_", rendered)
            self.assertIn("#112233", rendered)


if __name__ == "__main__":
    unittest.main()
