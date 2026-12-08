import copy
class TrailError(Exception):
    pass


class TrailMap:
    def __init__(self):
        self._state = {}
        self._state["huts"] = {}
        self._state["trails"] = {}

    def _set_state(self, new):
        self._state = new

    def add_hut(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["huts"]:
            raise TrailError(f"Hut '{name}' already exists.")
        new["huts"][name] = []
        new["trails"][name] = set()
        self._set_state(new)

    def add_trail(self, hut_a: str, hut_b: str) -> None:
        new = copy.deepcopy(self._state)
        if hut_a == hut_b:
            raise ValueError(f"Cannot add a trail from '{hut_a}' to itself.")
        if hut_a not in new["huts"] or hut_b not in new["huts"]:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b in new["trails"][hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' already exists.")
        new["trails"][hut_a].add(hut_b)
        new["trails"][hut_b].add(hut_a)
        new["huts"][hut_a].append(hut_b)
        new["huts"][hut_b].append(hut_a)
        self._set_state(new)

    def remove_trail(self, hut_a: str, hut_b: str) -> None:
        new = copy.deepcopy(self._state)
        if hut_a not in new["huts"] or hut_b not in new["huts"]:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b not in new["trails"][hut_a]:
            raise TrailError(f"No trail between '{hut_a}' and '{hut_b}'.")
        new["trails"][hut_a].remove(hut_b)
        new["trails"][hut_b].remove(hut_a)
        new["huts"][hut_a].remove(hut_b)
        new["huts"][hut_b].remove(hut_a)
        self._set_state(new)

    def close_hut(self, hut: str) -> int:
        new = copy.deepcopy(self._state)
        if hut not in new["huts"]:
            raise KeyError(f"Hut '{hut}' is not in use.")
        count = len(new["trails"][hut])
        for neighbor in list(new["trails"][hut]):
            if hut not in new["huts"] or neighbor not in new["huts"]:
                raise KeyError(f"One or both huts '{hut}' and '{neighbor}' are not in use.")
            if neighbor not in new["trails"][hut]:
                raise TrailError(f"No trail between '{hut}' and '{neighbor}'.")
            new["trails"][hut].remove(neighbor)
            new["trails"][neighbor].remove(hut)
            new["huts"][hut].remove(neighbor)
            new["huts"][neighbor].remove(hut)
        del new["huts"][hut]
        del new["trails"][hut]
        self._set_state(new)
        return count

    def merge_huts(self, hut: str, into_hut: str) -> None:
        new = copy.deepcopy(self._state)
        if hut == into_hut:
            raise ValueError(f"Cannot merge hut '{hut}' into itself.")
        if hut not in new["huts"] or into_hut not in new["huts"]:
            raise KeyError(f"One or both huts '{hut}' and '{into_hut}' are not in use.")
        for neighbor in list(new["trails"][hut]):
            if hut not in new["huts"] or neighbor not in new["huts"]:
                raise KeyError(f"One or both huts '{hut}' and '{neighbor}' are not in use.")
            if neighbor not in new["trails"][hut]:
                raise TrailError(f"No trail between '{hut}' and '{neighbor}'.")
            new["trails"][hut].remove(neighbor)
            new["trails"][neighbor].remove(hut)
            new["huts"][hut].remove(neighbor)
            new["huts"][neighbor].remove(hut)
            if into_hut == neighbor:
                raise ValueError(f"Cannot add a trail from '{into_hut}' to itself.")
            if into_hut not in new["huts"] or neighbor not in new["huts"]:
                raise KeyError(f"One or both huts '{into_hut}' and '{neighbor}' are not in use.")
            if neighbor in new["trails"][into_hut]:
                raise TrailError(f"Trail between '{into_hut}' and '{neighbor}' already exists.")
            new["trails"][into_hut].add(neighbor)
            new["trails"][neighbor].add(into_hut)
            new["huts"][into_hut].append(neighbor)
            new["huts"][neighbor].append(into_hut)
        del new["huts"][hut]
        del new["trails"][hut]
        self._set_state(new)

    def get_huts(self) -> list[str]:
        return list(self._state["huts"].keys())

    def get_neighbors(self, hut: str) -> list[str]:
        if hut not in self._state["huts"]:
            raise KeyError(f"Hut '{hut}' is not in use.")
        return self._state["huts"][hut]
