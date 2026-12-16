import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import create_autospec

from futils import FileListProvider, FileSelector


class TestFileSelector(unittest.TestCase):

    def setUp(self):
        self.provider = create_autospec(FileListProvider, spec_set=True, instance=True)
        self.selector = FileSelector()

    def select(self, indices: str, provided=None):
        """Call select_files_by_indices and return (result, printed output)"""
        if provided is not None:
            self.provider.subset.return_value = provided
        out = io.StringIO()
        with redirect_stdout(out):
            result = self.selector.select_files_by_indices(indices, self.provider)
        return result, out.getvalue()

    # --- Usual cases ---

    def test_select_several_indices(self):
        result, out = self.select("0,2", ["/home/a.txt", "/home/c.txt"])

        self.provider.subset.assert_called_once_with([0, 2])
        self.assertEqual(["/home/a.txt", "/home/c.txt"], result)
        self.assertEqual("Selected files:\n - a.txt\n - c.txt\n", out)

    def test_select_single_index(self):
        result, _ = self.select("3", ["/home/d.txt"])

        self.provider.subset.assert_called_once_with([3])
        self.assertEqual(["/home/d.txt"], result)

    def test_get_and_reset_returns_selection(self):
        self.select("0", ["/home/a.txt"])

        self.assertEqual(["/home/a.txt"], self.selector.get_and_reset())

    def test_get_and_reset_clears_selection(self):
        self.select("0", ["/home/a.txt"])
        self.selector.get_and_reset()

        self.assertEqual([], self.selector.get_and_reset())

    def test_get_and_reset_result_is_not_cleared(self):
        self.select("0", ["/home/a.txt"])

        result = self.selector.get_and_reset()

        self.assertEqual(["/home/a.txt"], result)

    def test_new_selection_replaces_previous(self):
        self.select("0", ["/home/a.txt"])
        self.select("1", ["/home/b.txt"])

        self.assertEqual(["/home/b.txt"], self.selector.get_and_reset())

    # --- Extreme cases ---

    def test_nothing_selected_initially(self):
        self.assertEqual([], self.selector.get_and_reset())

    def test_spaces_around_indices(self):
        self.select(" 1 , 3 ", [])

        self.provider.subset.assert_called_once_with([1, 3])

    def test_provider_returns_nothing(self):
        result, out = self.select("42", [])

        self.assertEqual([], result)
        self.assertEqual("Selected files:\n", out)

    def test_negative_index_is_passed_to_provider(self):
        self.select("-1", [])

        self.provider.subset.assert_called_once_with([-1])

    # --- Error cases ---

    def test_non_numeric_indices(self):
        result, out = self.select("a,b")

        self.assertEqual([], result)
        self.assertEqual("Invalid input. Please enter valid indices.\n", out)
        self.provider.subset.assert_not_called()

    def test_empty_input(self):
        result, out = self.select("")

        self.assertEqual([], result)
        self.assertEqual("Invalid input. Please enter valid indices.\n", out)

    def test_invalid_input_keeps_previous_selection(self):
        self.select("0", ["/home/a.txt"])
        self.select("x")

        self.assertEqual(["/home/a.txt"], self.selector.get_and_reset())

    def test_provider_error(self):
        self.provider.subset.side_effect = RuntimeError("boom")

        result, out = self.select("0")

        self.assertEqual([], result)
        self.assertEqual("Error selecting files: boom\n", out)


if __name__ == "__main__":
    unittest.main()
