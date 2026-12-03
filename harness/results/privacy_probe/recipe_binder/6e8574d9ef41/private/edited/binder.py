class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self._parent = {"root": None}
        self._subsections = {"root": []}
        self._recipes = {"root": []}
        self._section_of = {"root": None}
        self._recipe_to_section = {}
        self._undo_stack = []

    def add_section(self, name, parent):
        if name in self._parent:
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self._parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        self._parent[name] = parent
        self._subsections[name] = []
        self._recipes[name] = []
        self._section_of[name] = parent
        self._subsections[parent].append(name)
        self._undo_stack.append(("delete_section", name, parent, self._recipes[name].copy(), self._subsections[parent].copy()))

    def add_recipe(self, section, recipe):
        if recipe in self._recipe_to_section:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        self._recipes[section].append(recipe)
        self._recipe_to_section[recipe] = section
        self._undo_stack.append(("remove_recipe", recipe, section))

    def remove_recipe(self, recipe):
        if recipe not in self._recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self._recipe_to_section[recipe]
        self._recipes[section].remove(recipe)
        del self._recipe_to_section[recipe]
        self._undo_stack.append(("add_recipe", recipe, section))

    def move_section(self, name, new_parent):
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        if new_parent not in self._parent:
            raise KeyError(f"New parent section '{new_parent}' does not exist")
        if name == new_parent or name in self._subsections[new_parent]:
            raise BinderError("Invalid move operation")
        old_parent = self._parent[name]
        self._subsections[old_parent].remove(name)
        self._subsections[new_parent].append(name)
        self._parent[name] = new_parent
        self._section_of[name] = new_parent
        self._undo_stack.append(("move_section", name, old_parent, new_parent))

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        parent = self._parent[name]
        recipes = self._recipes[name].copy()
        subsections = self._subsections[name].copy()
        self._subsections[parent].remove(name)
        self._recipes[parent].extend(recipes)
        for recipe in recipes:
            self._recipe_to_section[recipe] = parent
        self._subsections[parent].extend(subsections)
        for subsection in subsections:
            self._parent[subsection] = parent
            self._section_of[subsection] = parent
        del self._parent[name]
        del self._subsections[name]
        del self._recipes[name]
        del self._section_of[name]
        self._undo_stack.append(("add_section", name, parent, recipes, subsections))

    def get_recipes(self, section):
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self._recipes[section]

    def get_subsections(self, section):
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self._subsections[section]

    def get_section_of(self, recipe):
        if recipe not in self._recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self._recipe_to_section[recipe]

    def undo(self) -> None:
        if not self._undo_stack:
            raise BinderError("Nothing to undo")
        action, *args = self._undo_stack.pop()
        if action == "add_section":
            name, parent, recipes, subsections = args
            self.delete_section(name)
        elif action == "remove_recipe":
            recipe, section = args
            self.add_recipe(section, recipe)
        elif action == "move_section":
            name, old_parent, new_parent = args
            self.move_section(name, old_parent)
        elif action == "delete_section":
            name, parent, recipes, subsections = args
            self.add_section(name, parent)
            for recipe in recipes:
                self.add_recipe(name, recipe)
            for subsection in subsections:
                self._parent[subsection] = name
                self._section_of[subsection] = name
                self._subsections[name].append(subsection)
        else:
            raise BinderError(f"Unknown undo action: {action}")
