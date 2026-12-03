class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self._parent = {}
        self._subsections = {}
        self._recipes = {}
        self._section_of = {}
        self._parent["root"] = None
        self._subsections["root"] = []
        self._recipes["root"] = []
        self._section_of["root"] = "root"
        self._history = []

    def _record_state(self):
        state = {
            "_parent": self._parent.copy(),
            "_subsections": self._subsections.copy(),
            "_recipes": self._recipes.copy(),
            "_section_of": self._section_of.copy(),
        }
        self._history.append(state)

    def _undo_state(self):
        if not self._history:
            raise BinderError("Nothing to undo")
        state = self._history.pop()
        self._parent = state["_parent"]
        self._subsections = state["_subsections"]
        self._recipes = state["_recipes"]
        self._section_of = state["_section_of"]

    def add_section(self, name, parent):
        if name in self._parent:
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self._parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        self._record_state()
        self._parent[name] = parent
        self._subsections[name] = []
        self._recipes[name] = []
        self._section_of[name] = name
        self._subsections[parent].append(name)

    def add_recipe(self, section, recipe):
        if recipe in self._section_of:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self._parent:
            raise KeyError(f"Section '{section}' does not exist")
        self._record_state()
        self._recipes[section].append(recipe)
        self._section_of[recipe] = section

    def remove_recipe(self, recipe):
        if recipe not in self._section_of:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self._section_of[recipe]
        self._record_state()
        self._recipes[section].remove(recipe)
        del self._section_of[recipe]

    def move_section(self, name, new_parent):
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        if new_parent not in self._parent:
            raise KeyError(f"Parent section '{new_parent}' does not exist")
        if new_parent == name or new_parent in self._subsections[name]:
            raise KeyError("Invalid new parent section")
        old_parent = self._parent[name]
        self._record_state()
        self._subsections[old_parent].remove(name)
        self._parent[name] = new_parent
        self._subsections[new_parent].append(name)
        for subsection in self._subsections[name]:
            self._parent[subsection] = name
        for recipe in self._recipes[name]:
            self._section_of[recipe] = name

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self._parent:
            raise KeyError(f"Section '{name}' does not exist")
        old_parent = self._parent[name]
        self._record_state()
        self._subsections[old_parent].remove(name)
        for subsection in self._subsections[name]:
            self._subsections[old_parent].append(subsection)
            self._parent[subsection] = old_parent
        for recipe in self._recipes[name]:
            self._recipes[old_parent].append(recipe)
            self._section_of[recipe] = old_parent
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
        if recipe not in self._section_of:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self._section_of[recipe]

    def undo(self):
        self._undo_state()
