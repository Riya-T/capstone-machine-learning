class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self._parent = {"root": None}
        self._subsections = {"root": []}
        self._recipes = {"root": []}
        self._section_of = {"root": None}
        self._recipes_by_name = {}
        self._history = []

    def add_section(self, name: str, parent: str) -> None:
        if name in self._parent or name == "root":
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self._parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        old_state = {
            "method": "add_section",
            "name": name,
            "parent": parent,
            "old_parent": None,
            "old_subsections": None,
            "old_recipes": None,
            "old_section_of": None,
            "old_recipes_by_name": {**self._recipes_by_name}
        }
        self._parent[name] = parent
        self._subsections[name] = []
        self._recipes[name] = []
        self._section_of[name] = parent
        self._subsections[parent].append(name)
        self._history.append(old_state)

    def add_recipe(self, section: str, recipe: str) -> None:
        if recipe in self._recipes_by_name:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        old_state = {
            "method": "add_recipe",
            "section": section,
            "recipe": recipe,
            "old_recipes": self._recipes[section].copy(),
            "old_recipes_by_name": {**self._recipes_by_name}
        }
        self._recipes[section].append(recipe)
        self._recipes_by_name[recipe] = section
        self._history.append(old_state)

    def remove_recipe(self, recipe: str) -> None:
        if recipe not in self._recipes_by_name:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self._recipes_by_name[recipe]
        old_state = {
            "method": "remove_recipe",
            "recipe": recipe,
            "section": section,
            "old_recipes": self._recipes[section].copy(),
            "old_recipes_by_name": {**self._recipes_by_name}
        }
        self._recipes[section].remove(recipe)
        del self._recipes_by_name[recipe]
        self._history.append(old_state)

    def move_section(self, name: str, new_parent: str) -> None:
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self._parent or new_parent not in self._parent:
            raise KeyError(f"Section '{name}' or '{new_parent}' does not exist")
        if new_parent == name or new_parent in self._subsections[name]:
            raise ValueError("Invalid move operation")
        old_parent = self._parent[name]
        old_index = self._subsections[old_parent].index(name)
        old_state = {
            "method": "move_section",
            "name": name,
            "old_parent": old_parent,
            "new_parent": new_parent,
            "old_subsections": self._subsections[old_parent].copy(),
            "old_subsections_new_parent": self._subsections[new_parent].copy(),
            "old_parent_name": self._parent[name],
            "old_index": old_index
        }
        self._subsections[old_parent].remove(name)
        self._subsections[new_parent].append(name)
        self._parent[name] = new_parent
        self._section_of[name] = new_parent
        self._history.append(old_state)

    def delete_section(self, name: str) -> None:
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        recipes = self._recipes[name]
        subsections = self._subsections[name]
        old_parent = self._parent[name]
        old_index = self._subsections[old_parent].index(name)
        old_state = {
            "method": "delete_section",
            "name": name,
            "old_parent": old_parent,
            "recipes": recipes.copy(),
            "subsections": subsections.copy(),
            "old_subsections": self._subsections[old_parent].copy(),
            "old_recipes": self._recipes[old_parent].copy(),
            "old_recipes_by_name": {**self._recipes_by_name},
            "old_index": old_index
        }
        self._subsections[old_parent].remove(name)
        self._recipes[old_parent].extend(recipes)
        self._subsections[old_parent].extend(subsections)
        for subsection in subsections:
            self._parent[subsection] = old_parent
            self._section_of[subsection] = old_parent
        del self._parent[name]
        del self._subsections[name]
        del self._recipes[name]
        del self._section_of[name]
        for recipe in recipes:
            self._recipes_by_name[recipe] = old_parent
        self._history.append(old_state)

    def undo(self) -> None:
        if not self._history:
            raise BinderError("Nothing to undo")
        last_operation = self._history.pop()
        method = last_operation["method"]
        if method == "add_section":
            self._undo_add_section(last_operation)
        elif method == "add_recipe":
            self._undo_add_recipe(last_operation)
        elif method == "remove_recipe":
            self._undo_remove_recipe(last_operation)
        elif method == "move_section":
            self._undo_move_section(last_operation)
        elif method == "delete_section":
            self._undo_delete_section(last_operation)

    def _undo_add_section(self, old_state):
        name = old_state["name"]
        parent = old_state["parent"]
        del self._parent[name]
        del self._subsections[name]
        del self._recipes[name]
        del self._section_of[name]
        self._subsections[parent].remove(name)
        self._recipes_by_name = old_state["old_recipes_by_name"]

    def _undo_add_recipe(self, old_state):
        section = old_state["section"]
        recipe = old_state["recipe"]
        self._recipes[section] = old_state["old_recipes"]
        del self._recipes_by_name[recipe]
        self._recipes_by_name = old_state["old_recipes_by_name"]

    def _undo_remove_recipe(self, old_state):
        recipe = old_state["recipe"]
        section = old_state["section"]
        self._recipes[section] = old_state["old_recipes"]
        self._recipes_by_name[recipe] = section
        self._recipes_by_name = old_state["old_recipes_by_name"]

    def _undo_move_section(self, old_state):
        name = old_state["name"]
        old_parent = old_state["old_parent"]
        new_parent = old_state["new_parent"]
        old_index = old_state["old_index"]
        self._subsections[old_parent].insert(old_index, name)
        self._subsections[new_parent].remove(name)
        self._parent[name] = old_parent
        self._section_of[name] = old_parent

    def _undo_delete_section(self, old_state):
        name = old_state["name"]
        old_parent = old_state["old_parent"]
        recipes = old_state["recipes"]
        subsections = old_state["subsections"]
        old_index = old_state["old_index"]
        self._subsections[old_parent].insert(old_index, name)
        self._recipes[old_parent] = old_state["old_recipes"]
        self._subsections[old_parent] = old_state["old_subsections"]
        self._recipes[name] = recipes
        self._subsections[name] = subsections
        self._parent[name] = old_parent
        self._section_of[name] = old_parent
        for subsection in subsections:
            self._parent[subsection] = name
            self._section_of[subsection] = name
        for recipe in recipes:
            self._recipes_by_name[recipe] = name
        self._recipes_by_name = old_state["old_recipes_by_name"]

    def get_recipes(self, section: str) -> list[str]:
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self._recipes[section]

    def get_subsections(self, section: str) -> list[str]:
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self._subsections[section]

    def get_section_of(self, recipe: str) -> str:
        if recipe not in self._recipes_by_name:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self._recipes_by_name[recipe]
