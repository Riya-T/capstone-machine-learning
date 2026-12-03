class BinderError(Exception):
    pass


class RecipeBinder:
    def __init__(self):
        self.parent = {"root": None}
        self.subsections = {"root": []}
        self.recipes = {"root": []}
        self.section_of = {"root": None}
        self.recipes_by_name = {}
        self.history = []

    def add_section(self, name: str, parent: str) -> None:
        if name in self.parent or name == "root":
            raise BinderError(f"Section '{name}' already exists")
        if parent not in self.parent:
            raise KeyError(f"Parent section '{parent}' does not exist")
        old_state = (
            "add_section",
            (name, parent),
            {
                "parent": self.parent.copy(),
                "subsections": self.subsections.copy(),
                "recipes": self.recipes.copy(),
                "section_of": self.section_of.copy(),
                "recipes_by_name": self.recipes_by_name.copy(),
            }
        )
        self.history.append(old_state)
        self.parent[name] = parent
        self.subsections[name] = []
        self.recipes[name] = []
        self.section_of[name] = parent
        self.subsections[parent].append(name)

    def add_recipe(self, section: str, recipe: str) -> None:
        if recipe in self.recipes_by_name:
            raise BinderError(f"Recipe '{recipe}' already exists")
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        old_state = (
            "add_recipe",
            (section, recipe),
            {
                "parent": self.parent.copy(),
                "subsections": self.subsections.copy(),
                "recipes": self.recipes.copy(),
                "section_of": self.section_of.copy(),
                "recipes_by_name": self.recipes_by_name.copy(),
            }
        )
        self.history.append(old_state)
        self.recipes[section].append(recipe)
        self.recipes_by_name[recipe] = section

    def remove_recipe(self, recipe: str) -> None:
        if recipe not in self.recipes_by_name:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        old_state = (
            "remove_recipe",
            (recipe,),
            {
                "parent": self.parent.copy(),
                "subsections": self.subsections.copy(),
                "recipes": self.recipes.copy(),
                "section_of": self.section_of.copy(),
                "recipes_by_name": self.recipes_by_name.copy(),
            }
        )
        self.history.append(old_state)
        section = self.recipes_by_name.pop(recipe)
        self.recipes[section].remove(recipe)

    def move_section(self, name: str, new_parent: str) -> None:
        if name == "root":
            raise BinderError("Cannot move the root section")
        if name not in self.parent or new_parent not in self.parent:
            raise KeyError(f"Section '{name}' or '{new_parent}' does not exist")
        if new_parent == name or new_parent in self.subsections[name]:
            raise ValueError("Invalid move operation")
        old_parent = self.parent[name]
        old_state = (
            "move_section",
            (name, new_parent),
            {
                "parent": self.parent.copy(),
                "subsections": self.subsections.copy(),
                "recipes": self.recipes.copy(),
                "section_of": self.section_of.copy(),
                "recipes_by_name": self.recipes_by_name.copy(),
            }
        )
        self.history.append(old_state)
        self.subsections[old_parent].remove(name)
        self.subsections[new_parent].append(name)
        self.parent[name] = new_parent
        self.section_of[name] = new_parent

    def delete_section(self, name: str) -> None:
        if name == "root":
            raise BinderError("Cannot delete the root section")
        if name not in self.parent:
            raise KeyError(f"Section '{name}' does not exist")
        recipes = self.recipes[name]
        subsections = self.subsections[name]
        old_parent = self.parent[name]
        old_state = (
            "delete_section",
            (name,),
            {
                "parent": self.parent.copy(),
                "subsections": self.subsections.copy(),
                "recipes": self.recipes.copy(),
                "section_of": self.section_of.copy(),
                "recipes_by_name": self.recipes_by_name.copy(),
            }
        )
        self.history.append(old_state)
        self.subsections[old_parent].remove(name)
        self.recipes[old_parent].extend(recipes)
        self.subsections[old_parent].extend(subsections)
        for subsection in subsections:
            self.parent[subsection] = old_parent
            self.section_of[subsection] = old_parent
        del self.parent[name]
        del self.subsections[name]
        del self.recipes[name]
        del self.section_of[name]
        for recipe in recipes:
            self.recipes_by_name[recipe] = old_parent

    def get_recipes(self, section: str) -> list[str]:
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.recipes[section]

    def get_subsections(self, section: str) -> list[str]:
        if section not in self.parent:
            raise KeyError(f"Section '{section}' does not exist")
        return self.subsections[section]

    def get_section_of(self, recipe: str) -> str:
        if recipe not in self.recipes_by_name:
            raise KeyError(f"Recipe '{recipe}' does not exist")
        return self.recipes_by_name[recipe]

    def undo(self) -> None:
        if not self.history:
            raise BinderError("Nothing to undo")
        method, args, state = self.history.pop()
        self.parent = state["parent"]
        self.subsections = state["subsections"]
        self.recipes = state["recipes"]
        self.section_of = state["section_of"]
        self.recipes_by_name = state["recipes_by_name"]
