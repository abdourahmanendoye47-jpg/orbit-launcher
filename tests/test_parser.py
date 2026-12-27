import unittest
from pathlib import Path
from orbit.config import LauncherConfig

ROOT = Path(__file__).resolve().parents[1]


class ParserTests(unittest.TestCase):
    def test_config_loads(self):
        config = LauncherConfig.from_file(ROOT / "config" / "orbit.config")
        self.assertEqual(config.name, "Orbit Launcher")
        self.assertEqual([menu.key for menu in config.menus], ["apps", "files", "power"])
        self.assertEqual(config.menus[0].submenus[0].action, "apps.all")
        self.assertEqual(config.theme.name, "Cyber Blue")
        self.assertEqual(config.theme.connector, "#19BFFF")

    def test_command_map(self):
        config = LauncherConfig.from_file(ROOT / "config" / "orbit.config")
        self.assertEqual(config.commands["terminal"], "kitty")


if __name__ == "__main__":
    unittest.main()
