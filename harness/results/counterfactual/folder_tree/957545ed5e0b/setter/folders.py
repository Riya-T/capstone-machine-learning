import copy
class FolderError(Exception):
    pass


class FolderTree:
    def __init__(self):
        self._state = {}
        self._state["tree"] = {"root": {"parent": None, "subfolders": [], "files": []}}
        self._state["folder_order"] = ["root"]

    def _set_state(self, new):
        self._state = new

    def add_folder(self, name: str, parent: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["tree"]:
            raise FolderError(f"Folder '{name}' already exists")
        if parent not in new["tree"]:
            raise KeyError(f"Folder '{parent}' does not exist")
        new["tree"][name] = {"parent": parent, "subfolders": [], "files": []}
        new["folder_order"].append(name)
        new["tree"][parent]["subfolders"].append(name)
        self._set_state(new)

    def add_file(self, folder: str, file: str) -> None:
        new = copy.deepcopy(self._state)
        if folder not in new["tree"]:
            raise KeyError(f"Folder '{folder}' does not exist")
        if file in new["tree"][folder]["files"]:
            raise ValueError(f"File '{file}' already exists in folder '{folder}'")
        new["tree"][folder]["files"].append(file)
        self._set_state(new)

    def remove_file(self, file: str) -> None:
        new = copy.deepcopy(self._state)
        found = False
        for folder in new["folder_order"]:
            if file in new["tree"][folder]["files"]:
                new["tree"][folder]["files"].remove(file)
                found = True
                break
        if not found:
            raise KeyError(f"File '{file}' does not exist")
        self._set_state(new)

    def move_folder(self, name: str, new_parent: str) -> None:
        new = copy.deepcopy(self._state)
        if name == "root":
            raise ValueError(f"Cannot move folder '{name}'")
        if new_parent == name:
            raise ValueError(f"Cannot move folder '{name}' into itself")
        if name not in new["tree"]:
            raise KeyError(f"Folder '{name}' does not exist")
        if new_parent not in new["tree"]:
            raise KeyError(f"Folder '{new_parent}' does not exist")
        parent = new["tree"][name]["parent"]
        new["tree"][name]["parent"] = new_parent
        new["tree"][parent]["subfolders"].remove(name)
        new["tree"][new_parent]["subfolders"].append(name)
        self._set_state(new)

    def delete_folder(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name == "root":
            raise ValueError(f"Cannot delete folder '{name}'")
        if name not in new["tree"]:
            raise KeyError(f"Folder '{name}' does not exist")
        if new["tree"][name]["subfolders"]:
            raise ValueError(f"Cannot delete folder '{name}' with subfolders")
        parent = new["tree"][name]["parent"]
        new["tree"][parent]["subfolders"].remove(name)
        del new["tree"][name]
        self._set_state(new)

    def get_files(self, folder: str) -> list[str]:
        if folder not in self._state["tree"]:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._state["tree"][folder]["files"]

    def get_subfolders(self, folder: str) -> list[str]:
        if folder not in self._state["tree"]:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._state["tree"][folder]["subfolders"]

    def get_parent(self, folder: str) -> str | None:
        if folder not in self._state["tree"]:
            raise KeyError(f"Folder '{folder}' does not exist")
        return self._state["tree"][folder]["parent"]
