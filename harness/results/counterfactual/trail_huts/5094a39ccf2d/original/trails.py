class TrailError(Exception):
    pass


class TrailMap:
    def __init__(self):
        self.huts = []
        self.trails = {}

    def add_hut(self, name: str) -> None:
        if name in self.huts:
            raise TrailError(f"Hut '{name}' already exists")
        self.huts.append(name)
        self.trails[name] = []

    def add_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a == hut_b:
            raise ValueError(f"Cannot add trail between the same hut: '{hut_a}'")
        if hut_a not in self.huts or hut_b not in self.huts:
            raise KeyError(f"One or both huts are not in use: '{hut_a}', '{hut_b}'")
        if hut_b in self.trails[hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' already exists")
        self.trails[hut_a].append(hut_b)
        self.trails[hut_b].append(hut_a)

    def remove_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a not in self.huts or hut_b not in self.huts:
            raise KeyError(f"One or both huts are not in use: '{hut_a}', '{hut_b}'")
        if hut_b not in self.trails[hut_a]:
            raise TrailError(f"Trail between '{hut_a}' and '{hut_b}' does not exist")
        self.trails[hut_a].remove(hut_b)
        self.trails[hut_b].remove(hut_a)

    def close_hut(self, hut: str) -> int:
        if hut not in self.huts:
            raise KeyError(f"Hut '{hut}' is not in use")
        trails_removed = len(self.trails[hut])
        for neighbor in self.trails[hut]:
            self.trails[neighbor].remove(hut)
        del self.trails[hut]
        self.huts.remove(hut)
        return trails_removed

    def merge_huts(self, hut: str, into_hut: str) -> None:
        if hut == into_hut:
            raise ValueError(f"Cannot merge hut with itself: '{hut}'")
        if hut not in self.huts or into_hut not in self.huts:
            raise KeyError(f"One or both huts are not in use: '{hut}', '{into_hut}'")
        for neighbor in self.trails[hut]:
            if neighbor != into_hut:
                self.trails[neighbor].remove(hut)
                self.trails[neighbor].append(into_hut)
                self.trails[into_hut].append(neighbor)
        del self.trails[hut]
        self.huts.remove(hut)

    def get_huts(self) -> list[str]:
        return self.huts

    def get_neighbors(self, hut: str) -> list[str]:
        if hut not in self.huts:
            raise KeyError(f"Hut '{hut}' is not in use")
        return self.trails[hut]
