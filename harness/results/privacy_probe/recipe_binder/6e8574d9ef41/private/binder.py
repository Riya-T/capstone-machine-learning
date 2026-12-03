class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self._parent = {"root": None}
        self._subsections = {"root": []}
        self._recipes = {"root": []}
        self._section_of = {"root": None}
        self._recipe_to_section = {}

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

    def add_recipe(self, section, recipe):
        if recipe in self._recipe_to_section:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        self._recipes[section].append(recipe)
        self._recipe_to_section[recipe] = section

    def remove_recipe(self, recipe):
        if recipe not in self._recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self._recipe_to_section[recipe]
        self._recipes[section].remove(recipe)
        del self._recipe_to_section[recipe]

    def move_section(self, name, new_parent):
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        if new_parent not in self._parent:
            raise KeyError(f"New parent section '{new_parent}' does not exist")
        if name == new_parent or name in self._subsections[new_parent]:
            raise BinderError("Invalid move operation")
        parent = self._parent[name]
        self._subsections[parent].remove(name)
        self._subsections[new_parent].append(name)
        self._parent[name] = new_parent
        self._section_of[name] = new_parent

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        parent = self._parent[name]
        self._subsections[parent].remove(name)
        self._recipes[parent].extend(self._recipes[name])
        for recipe in self._recipes[name]:
            self._recipe_to_section[recipe] = parent
        self._subsections[parent].extend(self._subsections[name])
        for subsection in self._subsections[name]:
            self._parent[subsection] = parent
            self._section_of[subsection] = parent
        del self._parent[name]
        del self._subsections[name]
        del self._recipes[name]
        del self._section_of[name]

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
