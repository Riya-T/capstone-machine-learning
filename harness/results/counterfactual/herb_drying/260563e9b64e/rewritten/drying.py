class DryingError(Exception):
    pass


class NotEnoughBundles(DryingError):
    pass


class DryingRoom:
    def __init__(self):
        self._racks = {}

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise DryingError(f"Rack '{name}' already exists")
        self._racks[name] = {}

    def hang(self, rack: str, herb: str, count: int) -> None:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if herb not in self._racks[rack]:
            self._racks[rack][herb] = 0
        self._racks[rack][herb] += count

    def take_down(self, rack: str, herb: str, count: int) -> None:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in self._racks[rack]:
            raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{rack}'")
        if self._racks[rack][herb] < count:
            raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
        self._racks[rack][herb] -= count
        if self._racks[rack][herb] == 0:
            del self._racks[rack][herb]

    def shift_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot shift bundles between the same rack")
        moved_count = 0
        for herb, count in list(self._racks[from_rack].items()):
            if from_rack not in self._racks:
                raise KeyError(f"Rack '{from_rack}' does not exist")
            if herb not in self._racks[from_rack]:
                raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{from_rack}'")
            if self._racks[from_rack][herb] < count:
                raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{from_rack}'")
            self._racks[from_rack][herb] -= count
            if self._racks[from_rack][herb] == 0:
                del self._racks[from_rack][herb]
            if to_rack not in self._racks:
                raise KeyError(f"Rack '{to_rack}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if herb not in self._racks[to_rack]:
                self._racks[to_rack][herb] = 0
            self._racks[to_rack][herb] += count
            moved_count += count
        return moved_count

    def dismantle_rack(self, name: str, into: str) -> int:
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        moved_count = 0
        for herb, count in list(self._racks[name].items()):
            if name not in self._racks:
                raise KeyError(f"Rack '{name}' does not exist")
            if herb not in self._racks[name]:
                raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{name}'")
            if self._racks[name][herb] < count:
                raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{name}'")
            self._racks[name][herb] -= count
            if self._racks[name][herb] == 0:
                del self._racks[name][herb]
            if into not in self._racks:
                raise KeyError(f"Rack '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if herb not in self._racks[into]:
                self._racks[into][herb] = 0
            self._racks[into][herb] += count
            moved_count += count
        del self._racks[name]
        return moved_count

    def get_count(self, rack: str, herb: str) -> int:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self._racks[rack].get(herb, 0)

    def get_herbs(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self._racks[rack].keys())

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())
