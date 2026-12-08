import copy
class GroupError(Exception):
    pass


class StudyGroups:
    def __init__(self):
        self._state = {}
        self._state["groups"] = {}
        self._state["group_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_group(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["groups"]:
            raise GroupError(f"Group '{name}' already exists")
        new["groups"][name] = []
        new["group_order"].append(name)
        self._set_state(new)

    def join(self, student: str, group: str) -> None:
        new = copy.deepcopy(self._state)
        if student in new["groups"].values():
            raise KeyError(f"Student '{student}' is already in a group")
        if group not in new["groups"]:
            raise KeyError(f"Group '{group}' does not exist")
        new["groups"][group].append(student)
        self._set_state(new)

    def leave(self, student: str) -> None:
        for group, members in self._state["groups"].items():
            if student in members:
                members.remove(student)
                return
        raise KeyError(f"Student '{student}' is not in any group")

    def swap_students(self, a: str, b: str) -> None:
        if a == b:
            raise ValueError(f"Cannot swap the same student '{a}' with themselves")
        for group, members in self._state["groups"].items():
            if a in members and b in members:
                index_a = members.index(a)
                index_b = members.index(b)
                members[index_a], members[index_b] = members[index_b], members[index_a]
                return
        raise KeyError(f"One or both students '{a}' and '{b}' are not in any group")

    def dissolve_group(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name == into:
            raise ValueError(f"Cannot dissolve group '{name}' into itself")
        if name not in new["groups"]:
            raise KeyError(f"Group '{name}' does not exist")
        if into not in new["groups"]:
            raise KeyError(f"Group '{into}' does not exist")
        moved_students = new["groups"][name]
        new["groups"][into].extend(moved_students)
        del new["groups"][name]
        new["group_order"].remove(name)
        self._set_state(new)
        return len(moved_students)

    def get_members(self, group: str) -> list[str]:
        if group not in self._state["groups"]:
            raise KeyError(f"Group '{group}' does not exist")
        return self._state["groups"][group]

    def get_groups(self) -> list[str]:
        return self._state["group_order"]
