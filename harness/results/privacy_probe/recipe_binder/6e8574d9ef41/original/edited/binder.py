class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self.parent = {"root": None}
        self.subsections = {"root": []}
        self.recipes = {"root": []}
        self.section_of = {"root": None}
        self.recipe_to_section = {}
        self.history = []  # Stack to keep track of operations

    def add_section(self, name, parent):
        if name in self.parent:
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self.parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        
        # Save the current state before the operation
        self.history.append({
            "method": "add_section",
            "name": name,
            "parent": parent,
            "old_parent": None,
            "old_subsections": None,
            "old_recipes": None,
            "old_section_of": None,
            "old_recipe_to_section": None
        })
        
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
        
        # Save the current state before the operation
        self.history.append({
            "method": "add_recipe",
            "section": section,
            "recipe": recipe,
            "old_section": None,
            "old_recipe_to_section": dict(self.recipe_to_section)
        })
        
        self.recipes[section].append(recipe)
        self.recipe_to_section[recipe] = section

    def remove_recipe(self, recipe):
        if recipe not in self.recipe_to_section:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        
        # Save the current state before the operation
        self.history.append({
            "method": "remove_recipe",
            "recipe": recipe,
            "old_section": self.recipe_to_section[recipe],
            "old_recipe_to_section": dict(self.recipe_to_section)
        })
        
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
        
        # Save the current state before the operation
        parent = self.parent[name]
        old_index = self.subsections[parent].index(name)
        self.history.append({
            "method": "move_section",
            "name": name,
            "old_parent": parent,
            "new_parent": new_parent,
            "old_subsections": list(self.subsections[parent]),
            "old_index": old_index,
            "old_section_of": dict(self.section_of)
        })
        
        self.subsections[parent].remove(name)
        self.subsections[new_parent].append(name)
        self.parent[name] = new_parent
        self.section_of[name] = new_parent

    def delete_section(self, name):
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        
        # Save the current state before the operation
        parent = self.parent[name]
        self.history.append({
            "method": "delete_section",
            "name": name,
            "old_parent": parent,
            "old_subsections": list(self.subsections[name]),
            "old_recipes": list(self.recipes[name]),
            "old_section_of": dict(self.section_of),
            "old_recipe_to_section": dict(self.recipe_to_section)
        })
        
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

    def undo(self):
        if not self.history:
            raise BinderError("Nothing to undo")
        
        operation = self.history.pop()
        method = operation["method"]
        
        if method == "add_section":
            self._undo_add_section(operation)
        elif method == "add_recipe":
            self._undo_add_recipe(operation)
        elif method == "remove_recipe":
            self._undo_remove_recipe(operation)
        elif method == "move_section":
            self._undo_move_section(operation)
        elif method == "delete_section":
            self._undo_delete_section(operation)

    def _undo_add_section(self, operation):
        name = operation["name"]
        parent = operation["parent"]
        self.subsections[parent].remove(name)
        del self.parent[name]
        del self.subsections[name]
        del self.recipes[name]
        del self.section_of[name]

    def _undo_add_recipe(self, operation):
        section = operation["section"]
        recipe = operation["recipe"]
        self.recipes[section].remove(recipe)
        del self.recipe_to_section[recipe]

    def _undo_remove_recipe(self, operation):
        recipe = operation["recipe"]
        old_section = operation["old_section"]
        self.recipes[old_section].append(recipe)
        self.recipe_to_section[recipe] = old_section

    def _undo_move_section(self, operation):
        name = operation["name"]
        old_parent = operation["old_parent"]
        new_parent = operation["new_parent"]
        old_index = operation["old_index"]
        self.subsections[new_parent].remove(name)
        self.subsections[old_parent].insert(old_index, name)
        self.parent[name] = old_parent
        self.section_of[name] = old_parent

    def _undo_delete_section(self, operation):
        name = operation["name"]
        old_parent = operation["old_parent"]
        old_subsections = operation["old_subsections"]
        old_recipes = operation["old_recipes"]
        old_section_of = operation["old_section_of"]
        old_recipe_to_section = operation["old_recipe_to_section"]
        
        self.subsections[old_parent].append(name)
        self.recipes[name] = old_recipes
        self.subsections[name] = old_subsections
        self.section_of.update(old_section_of)
        self.recipe_to_section.update(old_recipe_to_section)
        self.parent[name] = old_parent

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
