import copy
class TrailError(Exception):
    pass


class TrailMap:
    def __init__(self):
        self._state = {}
        self._state["huts"] = []
        self._state["trails"] = {}

    def _set_state(self, new):
        self._state = new

    def add_hut(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["huts"]:
            raise TrailError(f"Hut '{name}' already exists")
        new["huts"].append(name)
        new["trails"][name] = []
        self._set_state(new)

    def add_trail(self, hut_a: str, hut_b: str) -> None:
        new = copy.deepcopy(self._state)
        if hut_a == hut_b:
            raise ValueError(f"Cannot add trail between the same hut: '{hut_a}'")
        if hut_a not in new["huts"] or hut_b not in new["huts"]:
            raise KeyError(f"One or both huts are not in use: '{hut_a}', '{hut_b}'")
        if hut_b in new["trails"][hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' already exists")
        new["trails"][hut_a].append(hut_b)
        new["trails"][hut_b].append(hut_a)
        self._set_state(new)

    def remove_trail(self, hut_a: str, hut_b: str) -> None:
        new = copy.deepcopy(self._state)
        if hut_a not in new["huts"] or hut_b not in new["huts"]:
            raise KeyError(f"One or both huts are not in use: '{hut_a}', '{hut_b}'")
        if hut_b not in new["trails"][hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' does not exist")
        new["trails"][hut_a].remove(hut_b)
        new["trails"][hut_b].remove(hut_a)
        self._set_state(new)

    def close_hut(self, hut: str) -> int:
        new = copy.deepcopy(self._state)
        if hut not in new["huts"]:
            raise KeyError(f"Hut '{hut}' is not in use")
        trails_removed = len(new["trails"][hut])
        for neighbor in new["trails"][hut]:
            new["trails"][neighbor].remove(hut)
        del new["trails"][hut]
        new["huts"].remove(hut)
        self._set_state(new)
        return trails_removed

    def merge_huts(self, hut: str, into_hut: str) -> None:
        new = copy.deepcopy(self._state)
        if hut == into_hut:
            raise ValueError(f"Cannot merge hut with itself: '{hut}'")
        if hut not in new["huts"] or into_hut not in new["huts"]:
            raise KeyError(f"One or both huts are not in use: '{hut}', '{into_hut}'")
        for neighbor in new["trails"][hut]:
            if neighbor != into_hut:
                new["trails"][neighbor].remove(hut)
                new["trails"][neighbor].append(into_hut)
                new["trails"][into_hut].append(neighbor)
        del new["trails"][hut]
        new["huts"].remove(hut)
        self._set_state(new)

    def get_huts(self) -> list[str]:
        return self._state["huts"]

    def get_neighbors(self, hut: str) -> list[str]:
        if hut not in self._state["huts"]:
            raise KeyError(f"Hut '{hut}' is not in use")
        return self._state["trails"][hut]
