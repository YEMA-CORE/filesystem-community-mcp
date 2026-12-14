import tempfile
import unittest
from pathlib import Path
from core import Workspace

class ReadOnlyWorkspaceTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        root = Path(t.name)
        assets = root / "assets"
        assets.mkdir()
        (assets / "drafts").mkdir()
        (assets / "drafts" / "cover.txt").write_text("cover draft")
        (assets / "cover.txt").write_text("final cover")
        (assets / ".local.txt").write_text("ignored")
        (root / "outside.txt").write_text("not shared")
        (assets / "linked.txt").symlink_to(root / "outside.txt")
        self.w = Workspace(assets)
        self.addCleanup(self.w.close)

    def test_list_immediate_entries(self):
        self.assertEqual(self.w.list_directory(), ["cover.txt", "drafts/"])

    def test_filename_search_returns_relative_paths(self):
        self.assertEqual(self.w.find_files("COVER"), ["cover.txt", "drafts/cover.txt"])

    def test_read_text_does_not_change_source(self):
        self.assertEqual(self.w.read_text("cover.txt"), "final cover")

    def test_only_selected_workspace(self):
        for name in ("/outside.txt", "../outside.txt", "linked.txt", ".local.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.w.read_text(name)

    def test_read_has_hard_byte_limit(self):
        with self.assertRaises(ValueError):
            self.w.read_text("cover.txt", 1000000)
