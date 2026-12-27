from pathlib import Path
import os
import contextlib
import io
import tempfile
import unittest

from orbit.core.renderer import (
    renderer_from_config,
    renderer_override,
    choose_renderer,
)


class RendererConfigTests(unittest.TestCase):
    def test_override(self):
        self.assertEqual(renderer_override(["--renderer", "cairo"]), "cairo")
        self.assertEqual(renderer_override(["--renderer=software"]), "software")
        self.assertIsNone(renderer_override([]))

    def test_verbose_flag_is_accepted_by_bootstrap(self):
        # Keep the test deterministic by forcing Cairo, then verify that
        # normal mode prints one summary line and --verbose adds details.
        from orbit.core import renderer

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orbit.config"
            path.write_text('[renderer]\nmode = "cairo"\nverbose = false\n')

            old_renderer = os.environ.get("GSK_RENDERER")
            old_software = os.environ.get("LIBGL_ALWAYS_SOFTWARE")
            try:
                os.environ.pop("GSK_RENDERER", None)
                os.environ.pop("LIBGL_ALWAYS_SOFTWARE", None)

                normal = io.StringIO()
                with contextlib.redirect_stderr(normal):
                    renderer.bootstrap_renderer(path, ["--renderer", "cairo"])
                self.assertIn("[Orbit] Renderer: cairo", normal.getvalue())
                self.assertNotIn("Renderer details:", normal.getvalue())

                verbose = io.StringIO()
                with contextlib.redirect_stderr(verbose):
                    renderer.bootstrap_renderer(path, ["--renderer", "cairo", "--verbose"])
                self.assertIn("[Orbit] Renderer: cairo", verbose.getvalue())
                self.assertIn("Renderer details:", verbose.getvalue())
            finally:
                if old_renderer is None:
                    os.environ.pop("GSK_RENDERER", None)
                else:
                    os.environ["GSK_RENDERER"] = old_renderer
                if old_software is None:
                    os.environ.pop("LIBGL_ALWAYS_SOFTWARE", None)
                else:
                    os.environ["LIBGL_ALWAYS_SOFTWARE"] = old_software

    def test_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orbit.config"
            path.write_text('[renderer]\nmode = "cairo"\nverbose = true\n')
            self.assertEqual(renderer_from_config(path), ("cairo", True))

    def test_choices(self):
        self.assertEqual(choose_renderer("cairo").mode, "cairo")
        self.assertEqual(choose_renderer("software").mode, "opengl")
        self.assertTrue(choose_renderer("software").software)


if __name__ == "__main__":
    unittest.main()
