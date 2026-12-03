class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self._parent = {"root": None}
        self._subsections = {"root": []}
        self._recipes = {"root": []}
        self._section_of = {"root": None}
        self._recipes_by_name = {}

    def add_section(self, name: str, parent: str) -> None:
        if name in self._parent or name == "root":
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self._parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        self._parent[name] = parent
        self._subsections[name] = []
        self._recipes[name] = []
        self._section_of[name] = parent
        self._subsections[parent].append(name)

    def add_recipe(self, section: str, recipe: str) -> None:
        if recipe in self._recipes_by_name:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        self._recipes[section].append(recipe)
        self._recipes_by_name[recipe] = section

    def remove_recipe(self, recipe: str) -> None:
        if recipe not in self._recipes_by_name:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self._recipes_by_name.pop(recipe)
        self._recipes[section].remove(recipe)

    def move_section(self, name: str, new_parent: str) -> None:
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self._parent or new_parent not in self._parent:
            raise KeyError(f"Section '{name}' or '{new_parent}' does not exist")
        if new_parent == name or new_parent in self._subsections[name]:
            raise ValueError("Invalid move operation")
        old_parent = self._parent[name]
        self._subsections[old_parent].remove(name)
        self._subsections[new_parent].append(name)
        self._parent[name] = new_parent
        self._section_of[name] = new_parent

    def delete_section(self, name: str) -> None:
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        recipes = self._recipes[name]
        subsections = self._subsections[name]
        old_parent = self._parent[name]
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
