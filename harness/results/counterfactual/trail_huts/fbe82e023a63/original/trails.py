class TrailError(Exception):
    pass


class TrailMap:
    def __init__(self):
        self.huts = {}
        self.hut_order = []

    def add_hut(self, name: str) -> None:
        if name in self.huts:
            raise TrailError(f"Hut '{name}' already exists.")
        self.huts[name] = []
        self.hut_order.append(name)

    def add_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a == hut_b:
            raise ValueError(f"Cannot add trail between the same hut: '{hut_a}'.")
        if hut_a not in self.huts or hut_b not in self.huts:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b in self.huts[hut_a]:
            raise TrailError(f"Trails between '{hut_a}' and '{hut_b}' already exist.")
        self.huts[hut_a].append(hut_b)
        self.huts[hut_b].append(hut_a)

    def remove_trail(self, hut_a: str, hut_b: str) -> None:
        if hut_a not in self.huts or hut_b not in self.huts:
            raise KeyError(f"One or both huts '{hut_a}' and '{hut_b}' are not in use.")
        if hut_b not in self.huts[hut_a]:
            raise TrailError(f"No trail between '{hut_a}' and '{hut_b}'.")
        self.huts[hut_a].remove(hut_b)
        self.huts[hut_b].remove(hut_a)

    def close_hut(self, hut: str) -> int:
        if hut not in self.huts:
            raise KeyError(f"Hut '{hut}' is not in use.")
        trails_count = len(self.huts[hut])
        for neighbor in self.huts[hut]:
            self.huts[neighbor].remove(hut)
        del self.huts[hut]
        self.hut_order.remove(hut)
        return trails_count

    def merge_huts(self, hut: str, into_hut: str) -> None:
        if hut == into_hut:
            raise ValueError(f"Cannot merge hut with itself: '{hut}'.")
        if hut not in self.huts or into_hut not in self.huts:
            raise KeyError(f"One or both huts '{hut}' and '{into_hut}' are not in use.")
        for neighbor in self.huts[hut]:
            if neighbor != into_hut:
                self.huts[neighbor].remove(hut)
                self.huts[neighbor].append(into_hut)
                self.huts[into_hut].append(neighbor)
        del self.huts[hut]
        self.hut_order.remove(hut)

    def get_huts(self) -> list[str]:
        return self.hut_order

    def get_neighbors(self, hut: str) -> list[str]:
        if hut not in self.huts:
            raise KeyError(f"Hut '{hut}' is not in use.")
        return list(self.huts[hut])
