import unittest
from unittest.mock import call, create_autospec

from futils import FileSelection, UserInterface, FileSystem, FileManager


def fail_on(*failing_files):
    """Side effect raising an error only for the given files"""
    def side_effect(path, *_):
        if path in failing_files:
            raise OSError(f"cannot process {path}")
    return side_effect


class FileManagerTestCase(unittest.TestCase):
    """Common fixture: a FileManager with its three dependencies mocked"""

    def new_file_manager(self, selected_files=None, selection_error=None) -> FileManager:
        sel = create_autospec(FileSelection, spec_set=True, instance=True)
        fs = create_autospec(FileSystem, spec_set=True, instance=True)
        ui = create_autospec(UserInterface, spec_set=True, instance=True)

        if selection_error:
            sel.get_and_reset.side_effect = selection_error
        else:
            sel.get_and_reset.return_value = list(selected_files or [])
        return FileManager(sel, fs, ui)


class TestDeleteFiles(FileManagerTestCase):

    # --- Usual cases ---

    def test_delete_singlefile_list(self):
        test = self.new_file_manager(["file1"])

        actual = test.delete_files()

        self.assertEqual(1, actual)
        test.fs.delete.assert_called_once_with("file1")
        test.ui.error.assert_not_called()

    def test_delete_multiplefile_list(self):
        test = self.new_file_manager(["file1", "file2", "file3"])

        actual = test.delete_files()

        self.assertEqual(3, actual)
        self.assertEqual(
            [call("file1"), call("file2"), call("file3")],
            test.fs.delete.call_args_list,
        )
        test.ui.error.assert_not_called()

    def test_delete_resets_selection(self):
        test = self.new_file_manager(["file1"])

        test.delete_files()

        test.sel.get_and_reset.assert_called_once_with()

    def test_delete_does_not_copy_or_move(self):
        test = self.new_file_manager(["file1"])

        test.delete_files()

        test.fs.copy.assert_not_called()
        test.fs.move.assert_not_called()

    # --- Extreme cases ---

    def test_delete_empty_list(self):
        test = self.new_file_manager(selected_files=[])

        self.assertEqual(0, test.delete_files())
        test.fs.delete.assert_not_called()
        test.ui.error.assert_not_called()

    def test_delete_many_files(self):
        files = [f"file{i}" for i in range(1000)]
        test = self.new_file_manager(files)

        self.assertEqual(1000, test.delete_files())
        self.assertEqual(1000, test.fs.delete.call_count)

    # --- Error cases ---

    def test_delete_with_exception(self):
        test = self.new_file_manager(["file1"])
        test.fs.delete.side_effect = Exception("Delete failed")

        actual = test.delete_files()

        self.assertEqual(0, actual)
        test.ui.error.assert_called_once()
        test.fs.delete.assert_called_once_with("file1")

    def test_delete_error_message_names_action_and_file(self):
        test = self.new_file_manager(["file1"])
        test.fs.delete.side_effect = OSError("access denied")

        test.delete_files()

        test.ui.error.assert_called_once_with("Delete 'file1': access denied")

    def test_delete_first_file_fails_others_still_processed(self):
        test = self.new_file_manager(["file1", "file2", "file3"])
        test.fs.delete.side_effect = fail_on("file1")

        actual = test.delete_files()

        self.assertEqual(2, actual)
        self.assertEqual(3, test.fs.delete.call_count)
        test.ui.error.assert_called_once()

    def test_delete_middle_file_fails(self):
        test = self.new_file_manager(["file1", "file2", "file3"])
        test.fs.delete.side_effect = fail_on("file2")

        self.assertEqual(2, test.delete_files())
        test.fs.delete.assert_has_calls([call("file1"), call("file2"), call("file3")])

    def test_delete_all_files_fail(self):
        test = self.new_file_manager(["file1", "file2"])
        test.fs.delete.side_effect = OSError("boom")

        self.assertEqual(0, test.delete_files())
        self.assertEqual(2, test.ui.error.call_count)

    def test_delete_selection_error(self):
        test = self.new_file_manager(selection_error=RuntimeError("selection broken"))

        self.assertEqual(0, test.delete_files())
        test.fs.delete.assert_not_called()
        test.ui.error.assert_called_once_with("Delete: selection broken")


class CopyMoveTests:
    """Tests shared by copy_files and move_files (mixin, not run alone)"""
    action: str        # name of the FileSystem method ("copy" / "move")
    title: str         # title expected in error messages

    def run_action(self, test: FileManager, destination):
        return getattr(test, f"{self.action}_files")(destination)

    def fs_action(self, test: FileManager):
        return getattr(test.fs, self.action)

    def other_fs_actions(self, test: FileManager):
        return [getattr(test.fs, a) for a in ("copy", "move", "delete") if a != self.action]

    # --- Usual cases ---

    def test_singlefile_list(self):
        test = self.new_file_manager(["file1"])

        actual = self.run_action(test, "dest")

        self.assertEqual(1, actual)
        self.fs_action(test).assert_called_once_with("file1", "dest")
        test.ui.error.assert_not_called()

    def test_multiplefile_list(self):
        test = self.new_file_manager(["file1", "file2", "file3"])

        actual = self.run_action(test, "dest")

        self.assertEqual(3, actual)
        self.assertEqual(
            [call("file1", "dest"), call("file2", "dest"), call("file3", "dest")],
            self.fs_action(test).call_args_list,
        )

    def test_resets_selection(self):
        test = self.new_file_manager(["file1"])

        self.run_action(test, "dest")

        test.sel.get_and_reset.assert_called_once_with()

    def test_does_not_call_other_actions(self):
        test = self.new_file_manager(["file1"])

        self.run_action(test, "dest")

        for other in self.other_fs_actions(test):
            other.assert_not_called()

    # --- Extreme cases ---

    def test_empty_list(self):
        test = self.new_file_manager([])

        self.assertEqual(0, self.run_action(test, "dest"))
        self.fs_action(test).assert_not_called()
        test.ui.error.assert_not_called()

    def test_destination_with_spaces_and_unicode(self):
        test = self.new_file_manager(["file1"])

        self.run_action(test, "/tmp/dossier été")

        self.fs_action(test).assert_called_once_with("file1", "/tmp/dossier été")

    def test_none_destination(self):
        test = self.new_file_manager(["file1"])

        self.assertEqual(0, self.run_action(test, None))
        self.fs_action(test).assert_not_called()
        test.ui.error.assert_called_once_with(f"{self.title}: destination is missing")

    def test_empty_destination(self):
        test = self.new_file_manager(["file1"])

        self.assertEqual(0, self.run_action(test, ""))
        self.fs_action(test).assert_not_called()
        test.ui.error.assert_called_once_with(f"{self.title}: destination is missing")

    def test_blank_destination(self):
        test = self.new_file_manager(["file1"])

        self.assertEqual(0, self.run_action(test, "   "))
        self.fs_action(test).assert_not_called()
        test.ui.error.assert_called_once_with(f"{self.title}: destination is missing")

    def test_invalid_destination_keeps_selection(self):
        test = self.new_file_manager(["file1"])

        self.run_action(test, "")

        test.sel.get_and_reset.assert_not_called()

    # --- Error cases ---

    def test_single_file_fails(self):
        test = self.new_file_manager(["file1"])
        self.fs_action(test).side_effect = OSError("disk full")

        self.assertEqual(0, self.run_action(test, "dest"))
        test.ui.error.assert_called_once()

    def test_error_message_names_action_and_file(self):
        test = self.new_file_manager(["file1"])
        self.fs_action(test).side_effect = OSError("disk full")

        self.run_action(test, "dest")

        test.ui.error.assert_called_once_with(f"{self.title} 'file1': disk full")

    def test_one_file_fails_others_still_processed(self):
        test = self.new_file_manager(["file1", "file2", "file3"])
        self.fs_action(test).side_effect = fail_on("file2")

        self.assertEqual(2, self.run_action(test, "dest"))
        self.assertEqual(3, self.fs_action(test).call_count)
        test.ui.error.assert_called_once()

    def test_all_files_fail(self):
        test = self.new_file_manager(["file1", "file2"])
        self.fs_action(test).side_effect = OSError("boom")

        self.assertEqual(0, self.run_action(test, "dest"))
        self.assertEqual(2, test.ui.error.call_count)

    def test_selection_error(self):
        test = self.new_file_manager(selection_error=RuntimeError("selection broken"))

        self.assertEqual(0, self.run_action(test, "dest"))
        self.fs_action(test).assert_not_called()
        test.ui.error.assert_called_once_with(f"{self.title}: selection broken")


class TestCopyFiles(CopyMoveTests, FileManagerTestCase):
    action = "copy"
    title = "Copy"


class TestMoveFiles(CopyMoveTests, FileManagerTestCase):
    action = "move"
    title = "Move"


if __name__ == "__main__":
    unittest.main()
