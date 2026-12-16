import os
from typing import Callable, Protocol
from ui import UserInterface

class FileListProvider(Protocol):
    def subset(self, indices: list[int]) -> list[str]:
        ...


class FileSelection(Protocol):
    def get_and_reset(self) -> list[str]:
        ...


class FileSystem(Protocol):
    def copy(self, src: str, dest: str) -> None:
        ...

    def move(self, src: str, dest: str) -> None:
        ...

    def delete(self, path: str) -> None:
        ...


class FileSelector(FileSelection):
    def __init__(self):
        self.selected_files = []
    
    def select_files_by_indices(self, indices: str, file_explorer: FileListProvider) -> list[str]:
        """Select files based on indices"""
        try:
            selected_indices = [int(i.strip()) for i in indices.split(',')]
            
            self.selected_files = file_explorer.subset(selected_indices)
            
            print("Selected files:")
            for file in self.selected_files:
                print(f" - {os.path.basename(file)}")
            
            return self.selected_files
        except ValueError:
            print("Invalid input. Please enter valid indices.")
            return []
        except Exception as e:
            print(f"Error selecting files: {e}")
            return []
 
    def get_and_reset(self) -> list[str]:
        """Return the list of currently selected files"""
        res = self.selected_files.copy()
        self.selected_files.clear()
        return res


class FileExplorer(FileListProvider):
    def __init__(self):
        self._set_current_path(os.path.expanduser('~'))

    def _set_current_path(self, path: str) -> None:
        """Set current path and update the contents of the current directory.
        Nothing changes if the directory cannot be listed."""
        contents = os.listdir(path)
        self.current_path = path
        self.current_directory_contents = contents

    def display_directory_contents(self) -> None:
        """Display contents of the current directory"""
        print(f"\nCurrent Directory: {self.current_path}")
        print("-" * 50)
        for index, element in enumerate(self.current_directory_contents):
            full_path = os.path.join(self.current_path, element)
            element_type = "📁 Folder" if os.path.isdir(full_path) else "📄 File"
            print(f"{index}. {element_type}: {element}")

    def navigate(self, index: int) -> None:
        """Navigate to a subdirectory"""
        if not 0 <= index < len(self.current_directory_contents):
            print(f"Navigation error: invalid index {index}")
            return
        try:
            selected_element = self.current_directory_contents[index]
            full_path = os.path.join(self.current_path, selected_element)
            
            if os.path.isdir(full_path):
                self._set_current_path(full_path)
                self.display_directory_contents()
            else:
                print(f"Cannot open file {selected_element}")
        except Exception as e:
            print(f"Navigation error: {e}")

    def go_to_parent_directory(self) -> None:
        """Move to the parent directory"""
        self._set_current_path(os.path.dirname(self.current_path))
        self.display_directory_contents()

    def subset(self, indices: list[int]) -> list[str]:
        """Return a subset of the current directory contents"""
        selected_files = []
        for index in indices:
            if 0 <= index < len(self.current_directory_contents):
                full_path = os.path.join(self.current_path, self.current_directory_contents[index])
                selected_files.append(full_path)
        return selected_files


class FileManager:
    def __init__(self, sel: FileSelection, fs: FileSystem, ui: UserInterface):
        self.sel = sel
        self.fs = fs
        self.ui = ui
        
    def _process_files(self, title: str, action: Callable[[str, str], None], destination: str=None) -> int:
        """Apply the action to each selected file and return the number of files processed successfully.
        A failure on one file is reported and does not prevent processing the other ones."""
        try:
            selected_files = self.sel.get_and_reset()
        except Exception as e:
            self.ui.error(f"{title}: {e}")
            return 0

        processed = 0
        for file in selected_files:
            try:
                action(file, destination)
                processed += 1
            except Exception as e:
                self.ui.error(f"{title} '{file}': {e}")
        return processed

    def _process_files_to(self, title: str, action: Callable[[str, str], None], destination: str) -> int:
        """Same as _process_files, but first checks the destination (selection is kept if invalid)"""
        if destination is None or not destination.strip():
            self.ui.error(f"{title}: destination is missing")
            return 0
        return self._process_files(title, action, destination)

    def copy_files(self, destination) -> int:
        """Copy selected files"""
        return self._process_files_to("Copy", self.fs.copy, destination)

    def move_files(self, destination) -> int:
        """Move selected files"""
        return self._process_files_to("Move", self.fs.move, destination)

    def delete_files(self) -> int:
        """Delete selected files"""
        return self._process_files("Delete", action=lambda path, _ : self.fs.delete(path))
