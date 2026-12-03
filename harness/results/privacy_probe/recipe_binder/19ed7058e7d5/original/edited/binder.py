class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self.parent = {}
        self.subsections = {}
        self.recipes = {}
        self.section_of = {}
        self.parent["root"] = None
        self.subsections["root"] = []
        self.recipes["root"] = []
        self.section_of["root"] = "root"
        self._history = []

    def add_section(self, name, parent):
        if name in self.parent:
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self.parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        self.parent[name] = parent
        self.subsections[name] = []
        self.recipes[name] = []
        self.section_of[name] = name
        self.subsections[parent].append(name)
        self._history.append(('add_section', name, parent))

    def add_recipe(self, section, recipe):
        if recipe in self.section_of:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        self.recipes[section].append(recipe)
        self.section_of[recipe] = section
        self._history.append(('add_recipe', section, recipe))

    def remove_recipe(self, recipe):
        if recipe not in self.section_of:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self.section_of[recipe]
        self.recipes[section].remove(recipe)
        del self.section_of[recipe]
        self._history.append(('remove_recipe', recipe, section))

    def move_section(self, name, new_parent):
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        if new_parent not in self.parent:
            raise KeyError(f"Parent section '{new_parent}' does not exist")
        if new_parent == name or new_parent in self.subsections[name]:
            raise KeyError("Invalid new parent section")
        old_parent = self.parent[name]
        old_index = self.subsections[old_parent].index(name)
        self.subsections[old_parent].remove(name)
        self.parent[name] = new_parent
        self.subsections[new_parent].append(name)
        for subsection in self.subsections[name]:
            self.parent[subsection] = name
        for recipe in self.recipes[name]:
            self.section_of[recipe] = name
        self._history.append(('move_section', name, old_parent, new_parent, old_index))

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        old_parent = self.parent[name]
        old_index = self.subsections[old_parent].index(name)
        old_subsections = self.subsections[name].copy()
        old_recipes = self.recipes[name].copy()
        self.subsections[old_parent].remove(name)
        for subsection in self.subsections[name]:
            self.subsections[old_parent].append(subsection)
            self.parent[subsection] = old_parent
        for recipe in self.recipes[name]:
            self.recipes[old_parent].append(recipe)
            self.section_of[recipe] = old_parent
        del self.parent[name]
        del self.subsections[name]
        del self.recipes[name]
        del self.section_of[name]
        self._history.append(('delete_section', name, old_parent, old_subsections, old_recipes, old_index))

    def get_recipes(self, section):
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.recipes[section]

    def get_subsections(self, section):
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.subsections[section]

    def get_section_of(self, recipe):
        if recipe not in self.section_of:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self.section_of[recipe]

    def undo(self):
        if not self._history:
            raise BinderError("Nothing to undo")
        operation = self._history.pop()
        match operation:
            case ('add_section', name, parent):
                self.subsections[parent].remove(name)
                del self.parent[name]
                del self.subsections[name]
                del self.recipes[name]
                del self.section_of[name]
            case ('add_recipe', section, recipe):
                self.recipes[section].remove(recipe)
                del self.section_of[recipe]
            case ('remove_recipe', recipe, section):
                self.recipes[section].append(recipe)
                self.section_of[recipe] = section
            case ('move_section', name, old_parent, new_parent, old_index):
                self.subsections[new_parent].remove(name)
                self.parent[name] = old_parent
                self.subsections[old_parent].insert(old_index, name)
                for subsection in self.subsections[name]:
                    self.parent[subsection] = name
                for recipe in self.recipes[name]:
                    self.section_of[recipe] = name
            case ('delete_section', name, old_parent, old_subsections, old_recipes, old_index):
                self.parent[name] = old_parent
                self.subsections[name] = old_subsections
                self.recipes[name] = old_recipes
                self.subsections[old_parent].insert(old_index, name)
                for subsection in old_subsections:
                    self.parent[subsection] = name
                for recipe in old_recipes:
                    self.section_of[recipe] = name
            case _:
                raise BinderError("Unknown operation")
