class GroupError(Exception):
    pass


class StudyGroups:
    def __init__(self):
        self._groups = {}
        self._group_order = []

    def add_group(self, name: str) -> None:
        if name in self._groups:
            raise GroupError(f"Group '{name}' already exists.")
        self._groups[name] = []
        self._group_order.append(name)

    def get_groups(self) -> list[str]:
        return self._group_order

    def join(self, student: str, group: str) -> None:
        if group not in self._groups:
            raise KeyError(f"Group '{group}' does not exist.")
        if student in self._groups.values():
            raise KeyError(f"Student '{student}' is already in a group.")
        self._groups[group].append(student)

    def leave(self, student: str) -> None:
        for group, members in self._groups.items():
            if student in members:
                self._groups[group].remove(student)
                return
        raise KeyError(f"Student '{student}' is not in any group.")

    def swap_students(self, a: str, b: str) -> None:
        if a == b:
            raise ValueError(f"Cannot swap a student with themselves.")
        for group, members in self._groups.items():
            if a in members and b in members:
                index_a = members.index(a)
                index_b = members.index(b)
                members[index_a], members[index_b] = members[index_b], members[index_a]
                return
        raise KeyError(f"One or both students '{a}' and '{b}' are not in any group.")

    def dissolve_group(self, name: str, into: str) -> int:
        if name not in self._groups:
            raise KeyError(f"Group '{name}' does not exist.")
        if into not in self._groups:
            raise KeyError(f"Group '{into}' does not exist.")
        if name == into:
            raise ValueError(f"Cannot dissolve a group into itself.")
        moved_students = len(self._groups[name])
        self._groups[into].extend(self._groups[name])
        del self._groups[name]
        self._group_order.remove(name)
        return moved_students

    def get_members(self, group: str) -> list[str]:
        if group not in self._groups:
            raise KeyError(f"Group '{group}' does not exist.")
        return self._groups[group]
