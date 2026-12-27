import unittest
from pathlib import Path

from orbit.config import load_layout_config
from orbit.ui.layout import LayoutConfig, LayoutEngine

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_layout_config_loads(self):
        layout = load_layout_config(ROOT / "config" / "orbit.layout")
        self.assertEqual(layout.engine, "radial")
        self.assertEqual(layout.compact_modifier, "CTRL")
        self.assertTrue(layout.compact_enabled)

    def test_orbit_positions_differ_by_phase(self):
        config = LayoutConfig(engine="orbit", radius=100, start_angle=-90, angular_velocity=30)
        engine = LayoutEngine(config, 640, 640)
        fake_menu = type("Menu", (), {})()
        first = engine.menu_center(fake_menu, 0, 3, 154, 150, 64)
        engine.phase = 60
        second = engine.menu_center(fake_menu, 0, 3, 154, 150, 64)
        self.assertNotEqual(first, second)

    def test_tree_moves_children_to_right(self):
        config = LayoutConfig(engine="tree", tree_direction="right")
        engine = LayoutEngine(config, 640, 640)
        fake_menu = type("Menu", (), {"radius": 88})()
        child = engine.child_center(fake_menu, 0, 3, 0, 3, 154, 150, 64, 110, 38, 1.0, False)
        menu = engine.menu_center(fake_menu, 0, 3, 154, 150, 64)
        self.assertGreater(child[0], menu[0])


if __name__ == "__main__":
    unittest.main()
