class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self.parent = {"root": None}
        self.subsections = {"root": []}
        self.recipes = {"root": []}
        self.section_of = {"root": None}
        self.recipe_to_section = {}

    def add_section(self, name, parent):
        if name in self.parent:
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self.parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        self.parent[name] = parent
        self.subsections[name] = []
        self.recipes[name] = []
        self.section_of[name] = parent
        self.subsections[parent].append(name)

    def add_recipe(self, section, recipe):
        if recipe in self.recipe_to_section:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        self.recipes[section].append(recipe)
        self.recipe_to_section[recipe] = section

    def remove_recipe(self, recipe):
        if recipe not in self.recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        section = self.recipe_to_section[recipe]
        self.recipes[section].remove(recipe)
        del self.recipe_to_section[recipe]

    def move_section(self, name, new_parent):
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        if new_parent not in self.parent:
            raise KeyError(f"New parent section '{new_parent}' does not exist")
        if name == new_parent or name in self.subsections[new_parent]:
            raise BinderError("Invalid move operation")
        parent = self.parent[name]
        self.subsections[parent].remove(name)
        self.subsections[new_parent].append(name)
        self.parent[name] = new_parent
        self.section_of[name] = new_parent

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        parent = self.parent[name]
        self.subsections[parent].remove(name)
        self.recipes[parent].extend(self.recipes[name])
        for recipe in self.recipes[name]:
            self.recipe_to_section[recipe] = parent
        self.subsections[parent].extend(self.subsections[name])
        for subsection in self.subsections[name]:
            self.parent[subsection] = parent
            self.section_of[subsection] = parent
        del self.parent[name]
        del self.subsections[name]
        del self.recipes[name]
        del self.section_of[name]

    def get_recipes(self, section):
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.recipes[section]

    def get_subsections(self, section):
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.subsections[section]

    def get_section_of(self, recipe):
        if recipe not in self.recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self.recipe_to_section[recipe]
