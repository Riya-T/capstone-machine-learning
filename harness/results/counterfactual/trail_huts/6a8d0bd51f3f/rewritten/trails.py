class TrailError(Exception):
    pass


class TrailMap:
    def __init__(self):
        self._huts = {}
        self._trails = {}

    def add_hut(self, name: str) -> None:
        if name in self._huts:
            raise TrailError(f"Hut '{name}' already exists.")
        self._huts[name] = []
        self._trails[name] = set()

    def add_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a == hut_b:
            raise ValueError(f"Cannot add a trail from '{hut_a}' to itself.")
        if hut_a not in self._huts or hut_b not in self._huts:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b in self._trails[hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' already exists.")
        self._trails[hut_a].add(hut_b)
        self._trails[hut_b].add(hut_a)
        self._huts[hut_a].append(hut_b)
        self._huts[hut_b].append(hut_a)

    def remove_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a not in self._huts or hut_b not in self._huts:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b not in self._trails[hut_a]:
            raise TrailError(f"No trail between '{hut_a}' and '{hut_b}'.")
        self._trails[hut_a].remove(hut_b)
        self._trails[hut_b].remove(hut_a)
        self._huts[hut_a].remove(hut_b)
        self._huts[hut_b].remove(hut_a)

    def close_hut(self, hut: str) -> int:
        if hut not in self._huts:
            raise KeyError(f"Hut '{hut}' is not in use.")
        count = len(self._trails[hut])
        for neighbor in list(self._trails[hut]):
            if hut not in self._huts or neighbor not in self._huts:
                raise KeyError(f"One or both huts '{hut}' and '{neighbor}' are not in use.")
            if neighbor not in self._trails[hut]:
                raise TrailError(f"No trail between '{hut}' and '{neighbor}'.")
            self._trails[hut].remove(neighbor)
            self._trails[neighbor].remove(hut)
            self._huts[hut].remove(neighbor)
            self._huts[neighbor].remove(hut)
        del self._huts[hut]
        del self._trails[hut]
        return count

    def merge_huts(self, hut: str, into_hut: str) -> None:
        if hut == into_hut:
            raise ValueError(f"Cannot merge hut '{hut}' into itself.")
        if hut not in self._huts or into_hut not in self._huts:
            raise KeyError(f"One or both huts '{hut}' and '{into_hut}' are not in use.")
        for neighbor in list(self._trails[hut]):
            if hut not in self._huts or neighbor not in self._huts:
                raise KeyError(f"One or both huts '{hut}' and '{neighbor}' are not in use.")
            if neighbor not in self._trails[hut]:
                raise TrailError(f"No trail between '{hut}' and '{neighbor}'.")
            self._trails[hut].remove(neighbor)
            self._trails[neighbor].remove(hut)
            self._huts[hut].remove(neighbor)
            self._huts[neighbor].remove(hut)
            if into_hut == neighbor:
                raise ValueError(f"Cannot add a trail from '{into_hut}' to itself.")
            if into_hut not in self._huts or neighbor not in self._huts:
                raise KeyError(f"One or both huts '{into_hut}' and '{neighbor}' are not in use.")
            if neighbor in self._trails[into_hut]:
                raise TrailError(f"Trail between '{into_hut}' and '{neighbor}' already exists.")
            self._trails[into_hut].add(neighbor)
            self._trails[neighbor].add(into_hut)
            self._huts[into_hut].append(neighbor)
            self._huts[neighbor].append(into_hut)
        del self._huts[hut]
        del self._trails[hut]

    def get_huts(self) -> list[str]:
        return list(self._huts.keys())

    def get_neighbors(self, hut: str) -> list[str]:
        if hut not in self._huts:
            raise KeyError(f"Hut '{hut}' is not in use.")
        return self._huts[hut]
