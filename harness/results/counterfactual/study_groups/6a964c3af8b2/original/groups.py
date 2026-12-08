class GroupError(Exception):
    pass


class StudyGroups:
    def __init__(self):
        self.groups = {}
        self.group_order = []

    def add_group(self, name: str) -> None:
        if name in self.groups:
            raise GroupError(f"Group '{name}' already exists")
        self.groups[name] = []
        self.group_order.append(name)

    def join(self, student: str, group: str) -> None:
        if group not in self.groups:
            raise KeyError(f"Group '{group}' does not exist")
        if student in self.groups[group]:
            raise KeyError(f"Student '{student}' is already in group '{group}'")
        self.groups[group].append(student)

    def leave(self, student: str) -> None:
        for group in self.groups:
            if student in self.groups[group]:
                self.groups[group].remove(student)
                return
        raise KeyError(f"Student '{student}' is not in any group")

    def swap_students(self, a: str, b: str) -> None:
        if a == b:
            raise ValueError(f"Cannot swap the same student: '{a}'")
        for group in self.groups:
            if a in self.groups[group] and b in self.groups[group]:
                index_a = self.groups[group].index(a)
                index_b = self.groups[group].index(b)
                self.groups[group][index_a], self.groups[group][index_b] = (
                    self.groups[group][index_b],
                    self.groups[group][index_a],
                )
                return
        raise KeyError(f"One or both students '{a}' and '{b}' are not in any group")

    def dissolve_group(self, name: str, into: str) -> int:
        if name not in self.groups:
            raise KeyError(f"Group '{name}' does not exist")
        if into not in self.groups:
            raise KeyError(f"Group '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot dissolve group into itself: '{name}'")
        moved_students = len(self.groups[name])
        self.groups[into].extend(self.groups[name])
        del self.groups[name]
        self.group_order.remove(name)
        return moved_students

    def get_members(self, group: str) -> list[str]:
        if group not in self.groups:
            raise KeyError(f"Group '{group}' does not exist")
        return self.groups[group]

    def get_groups(self) -> list[str]:
        return self.group_order
