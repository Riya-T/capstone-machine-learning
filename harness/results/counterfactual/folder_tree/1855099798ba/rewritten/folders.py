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
            raise ValueError(f"File '{file}' already exists in folder '{folder}'")
        self._tree[folder]["files"].append(file)

    def remove_file(self, file: str) -> None:
        found = False
        for folder, data in self._tree.items():
            if file in data["files"]:
                data["files"].remove(file)
                found = True
                break
        if not found:
            raise KeyError(f"File '{file}' does not exist")

    def move_folder(self, name: str, new_parent: str) -> None:
        if name == "root":
            raise ValueError(f"Cannot move the root folder")
        if new_parent == name:
            raise ValueError(f"Cannot move a folder into itself")
        if name not in self._tree:
            raise KeyError(f"Folder '{name}' does not exist")
        if new_parent not in self._tree:
            raise KeyError(f"New parent folder '{new_parent}' does not exist")
        parent = self._tree[name]["parent"]
        self._tree[name]["parent"] = new_parent
        self._tree[parent]["subfolders"].remove(name)
        self._tree[new_parent]["subfolders"].append(name)

    def delete_folder(self, name: str) -> None:
        if name == "root":
            raise ValueError(f"Cannot delete the root folder")
        if name not in self._tree:
            raise KeyError(f"Folder '{name}' does not exist")
        if self._tree[name]["subfolders"]:
            raise ValueError(f"Cannot delete a folder that still has subfolders")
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
