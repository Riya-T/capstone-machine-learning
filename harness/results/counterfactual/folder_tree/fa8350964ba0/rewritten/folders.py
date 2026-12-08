class FolderError(Exception):
    pass


class FolderTree:
    def __init__(self):
        self._tree = {
            "root": {
                "parent": None,
                "subfolders": [],
                "files": []
            }
        }

    def add_folder(self, name: str, parent: str) -> None:
        if name in self._tree:
            raise FolderError(f"Folder '{name}' already exists")
        if parent not in self._tree:
            raise KeyError(f"Parent folder '{parent}' does not exist")
        self._tree[name] = {
            "parent": parent,
            "subfolders": [],
            "files": []
        }
        self._tree[parent]["subfolders"].append(name)

    def add_file(self, folder: str, file: str) -> None:
        if folder not in self._tree:
            raise KeyError(f"Folder '{folder}' does not exist")
        if file in self._tree[folder]["files"]:
            raise FolderError(f"File '{file}' already exists in folder '{folder}'")
        self._tree[folder]["files"].append(file)

    def remove_file(self, file: str) -> None:
        for folder in self._tree:
            if file in self._tree[folder]["files"]:
                self._tree[folder]["files"].remove(file)
                return
        raise KeyError(f"File '{file}' does not exist")

    def move_folder(self, name: str, new_parent: str) -> None:
        if name == "root":
            raise ValueError("Cannot move the root folder")
        if new_parent == name:
            raise ValueError("Cannot move a folder into itself")
        if name not in self._tree:
            raise KeyError(f"Folder '{name}' does not exist")
        if new_parent not in self._tree:
            raise KeyError(f"Parent folder '{new_parent}' does not exist")
        parent = self._tree[name]["parent"]
        self._tree[parent]["subfolders"].remove(name)
        self._tree[name]["parent"] = new_parent
        self._tree[new_parent]["subfolders"].append(name)

    def delete_folder(self, name: str) -> None:
        if name == "root":
            raise ValueError("Cannot delete the root folder")
        if name not in self._tree:
            raise KeyError(f"Folder '{name}' does not exist")
        if self._tree[name]["subfolders"]:
            raise ValueError(f"Cannot delete folder '{name}' with subfolders")
        parent = self._tree[name]["parent"]
        self._tree[parent]["subfolders"].remove(name)
        del self._tree[name]

    def get_files(self, folder: str) -> list[str]:
        if folder not in self._tree:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._tree[folder]["files"]

    def get_subfolders(self, folder: str) -> list[str]:
        if folder not in self._tree:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._tree[folder]["subfolders"]

    def get_parent(self, folder: str) -> str | None:
        if folder not in self._tree:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._tree[folder]["parent"]
