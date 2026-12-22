"""The patched GUI must load a fresh module graph after a normal page reload."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "patch_gui", Path(__file__).parents[1] / "scripts/patch_nomad_gui.py"
)
patch_gui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_gui)


class GuiAssetVersioningTest(unittest.TestCase):
    def test_html_imports_and_cycles_use_one_version_without_dropping_old_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "assets"
            assets.mkdir()
            (root / "index.html").write_text(
                '<script src="/assets/index-old.js"></script>'
            )
            (assets / "index-old.js").write_text('import "./route-old.js"')
            (assets / "route-old.js").write_text(
                'import "./entry-old.js"; import "./cycle-old.js"'
            )
            (assets / "cycle-old.js").write_text('import "./route-old.js"')
            (assets / "entry-old.js").write_text("export const patched = true")
            (assets / "unrelated.js").write_text("export const untouched = true")
            mapping = patch_gui.version_gui_imports(root, ("entry-old.js",))
            self.assertEqual(
                set(mapping),
                {"index-old.js", "route-old.js", "entry-old.js", "cycle-old.js"},
            )
            self.assertIn(mapping["index-old.js"], (root / "index.html").read_text())
            for old, new in mapping.items():
                self.assertTrue((assets / old).exists())
                self.assertTrue((assets / new).exists())
            self.assertIn(
                mapping["entry-old.js"], (assets / mapping["route-old.js"]).read_text()
            )
            self.assertIn(
                mapping["route-old.js"], (assets / mapping["cycle-old.js"]).read_text()
            )
            self.assertEqual(
                (assets / "unrelated.js").read_text(), "export const untouched = true"
            )

    def test_a_new_patch_changes_the_entry_script_url(self):
        urls = []
        for content in ("old handler", "new handler"):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "assets").mkdir()
                (root / "assets/index.js").write_text('import "./entry.js"')
                (root / "assets/entry.js").write_text(content)
                (root / "index.html").write_text(
                    '<script src="/assets/index.js"></script>'
                )
                patch_gui.version_gui_imports(root, ("entry.js",))
                urls.append((root / "index.html").read_text())
        self.assertNotEqual(*urls)


if __name__ == "__main__":
    unittest.main()
