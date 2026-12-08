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
        if group not in new["groups"]:
            raise KeyError(f"Group '{group}' does not exist")
        if student in new["groups"][group]:
            raise KeyError(f"Student '{student}' is already in group '{group}'")
        new["groups"][group].append(student)
        self._set_state(new)

    def leave(self, student: str) -> None:
        new = copy.deepcopy(self._state)
        for group in new["groups"]:
            if student in new["groups"][group]:
                new["groups"][group].remove(student)
                self._set_state(new)
                return
        raise KeyError(f"Student '{student}' is not in any group")

    def swap_students(self, a: str, b: str) -> None:
        if a == b:
            raise ValueError(f"Cannot swap the same student: '{a}'")
        for group in self._state["groups"]:
            if a in self._state["groups"][group] and b in self._state["groups"][group]:
                index_a = self._state["groups"][group].index(a)
                index_b = self._state["groups"][group].index(b)
                self._state["groups"][group][index_a], self._state["groups"][group][index_b] = (
                    self._state["groups"][group][index_b],
                    self._state["groups"][group][index_a],
                )
                return
        raise KeyError(f"One or both students '{a}' and '{b}' are not in any group")

    def dissolve_group(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["groups"]:
            raise KeyError(f"Group '{name}' does not exist")
        if into not in new["groups"]:
            raise KeyError(f"Group '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot dissolve group into itself: '{name}'")
        moved_students = len(new["groups"][name])
        new["groups"][into].extend(new["groups"][name])
        del new["groups"][name]
        new["group_order"].remove(name)
        self._set_state(new)
        return moved_students

    def get_members(self, group: str) -> list[str]:
        if group not in self._state["groups"]:
            raise KeyError(f"Group '{group}' does not exist")
        return self._state["groups"][group]

    def get_groups(self) -> list[str]:
        return self._state["group_order"]
