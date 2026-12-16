import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from futils import FileExplorer


class TestFileExplorer(unittest.TestCase):
    """FileExplorer on a real temporary tree: <tmp>/docs/inner.txt and <tmp>/a.txt"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self._tmp.name)
        os.mkdir(os.path.join(self.root, "docs"))
        open(os.path.join(self.root, "docs", "inner.txt"), "w").close()
        open(os.path.join(self.root, "a.txt"), "w").close()

        with patch("futils.os.path.expanduser", return_value=self.root) as home:
            self.explorer = FileExplorer()
        home.assert_called_once_with("~")

    def tearDown(self):
        self._tmp.cleanup()

    def index_of(self, name: str) -> int:
        return self.explorer.current_directory_contents.index(name)

    def run_quiet(self, action, *args):
        """Run an explorer method and return what it printed"""
        out = io.StringIO()
        with redirect_stdout(out):
            action(*args)
        return out.getvalue()

    def expected_display(self, path: str, entries: list[str]) -> str:
        lines = [f"\nCurrent Directory: {path}", "-" * 50]
        for i, name in enumerate(entries):
            kind = "📁 Folder" if os.path.isdir(os.path.join(path, name)) else "📄 File"
            lines.append(f"{i}. {kind}: {name}")
        return "\n".join(lines) + "\n"

    # --- Usual cases ---

    def test_starts_in_home_directory(self):
        self.assertEqual(self.root, self.explorer.current_path)
        self.assertCountEqual(["docs", "a.txt"], self.explorer.current_directory_contents)

    def test_display_directory_contents(self):
        out = self.run_quiet(self.explorer.display_directory_contents)

        self.assertEqual(
            self.expected_display(self.root, self.explorer.current_directory_contents), out
        )

    def test_navigate_into_folder(self):
        docs = os.path.join(self.root, "docs")

        out = self.run_quiet(self.explorer.navigate, self.index_of("docs"))

        self.assertEqual(docs, self.explorer.current_path)
        self.assertEqual(["inner.txt"], self.explorer.current_directory_contents)
        self.assertEqual(self.expected_display(docs, ["inner.txt"]), out)

    def test_go_to_parent_directory(self):
        parent = os.path.dirname(self.root)

        out = self.run_quiet(self.explorer.go_to_parent_directory)

        self.assertEqual(parent, self.explorer.current_path)
        self.assertIn(os.path.basename(self.root), self.explorer.current_directory_contents)
        self.assertTrue(out.startswith(f"\nCurrent Directory: {parent}\n"))

    def test_navigate_then_back_to_parent(self):
        self.run_quiet(self.explorer.navigate, self.index_of("docs"))
        self.run_quiet(self.explorer.go_to_parent_directory)

        self.assertEqual(self.root, self.explorer.current_path)

    def test_subset(self):
        i_docs, i_a = self.index_of("docs"), self.index_of("a.txt")

        result = self.explorer.subset([i_a, i_docs])

        self.assertEqual(
            [os.path.join(self.root, "a.txt"), os.path.join(self.root, "docs")], result
        )

    # --- Extreme cases ---

    def test_display_empty_directory(self):
        self.run_quiet(self.explorer.navigate, self.index_of("docs"))
        os.remove(os.path.join(self.root, "docs", "inner.txt"))
        self.run_quiet(self.explorer.go_to_parent_directory)
        self.run_quiet(self.explorer.navigate, self.index_of("docs"))

        out = self.run_quiet(self.explorer.display_directory_contents)

        self.assertEqual(self.expected_display(os.path.join(self.root, "docs"), []), out)

    def test_go_to_parent_from_root_stays_at_root(self):
        self.explorer._set_current_path("/")

        self.run_quiet(self.explorer.go_to_parent_directory)

        self.assertEqual("/", self.explorer.current_path)

    def test_subset_empty(self):
        self.assertEqual([], self.explorer.subset([]))

    def test_subset_ignores_out_of_range_indices(self):
        self.assertEqual([], self.explorer.subset([2, 99]))

    def test_subset_ignores_negative_indices(self):
        self.assertEqual([], self.explorer.subset([-1]))

    def test_subset_bounds(self):
        last = len(self.explorer.current_directory_contents) - 1
        first_name = self.explorer.current_directory_contents[0]
        last_name = self.explorer.current_directory_contents[last]

        self.assertEqual(
            [os.path.join(self.root, first_name), os.path.join(self.root, last_name)],
            self.explorer.subset([0, last]),
        )

    # --- Error cases ---

    def test_navigate_into_file(self):
        out = self.run_quiet(self.explorer.navigate, self.index_of("a.txt"))

        self.assertEqual("Cannot open file a.txt\n", out)
        self.assertEqual(self.root, self.explorer.current_path)

    def test_navigate_out_of_range(self):
        out = self.run_quiet(self.explorer.navigate, 99)

        self.assertEqual("Navigation error: invalid index 99\n", out)
        self.assertEqual(self.root, self.explorer.current_path)

    def test_navigate_just_past_last_index(self):
        size = len(self.explorer.current_directory_contents)

        out = self.run_quiet(self.explorer.navigate, size)

        self.assertEqual(f"Navigation error: invalid index {size}\n", out)

    def test_navigate_negative_index(self):
        out = self.run_quiet(self.explorer.navigate, -1)

        self.assertEqual("Navigation error: invalid index -1\n", out)
        self.assertEqual(self.root, self.explorer.current_path)

    def test_navigate_permission_denied_keeps_state(self):
        contents = list(self.explorer.current_directory_contents)

        with patch("futils.os.listdir", side_effect=PermissionError("denied")):
            out = self.run_quiet(self.explorer.navigate, self.index_of("docs"))

        self.assertEqual("Navigation error: denied\n", out)
        self.assertEqual(self.root, self.explorer.current_path)
        self.assertEqual(contents, self.explorer.current_directory_contents)

    def test_go_to_parent_permission_denied_keeps_state(self):
        with patch("futils.os.listdir", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                self.explorer.go_to_parent_directory()

        self.assertEqual(self.root, self.explorer.current_path)


if __name__ == "__main__":
    unittest.main()
