class CellarError(Exception):
    pass


class NotEnoughBottles(CellarError):
    pass


class Cellar:
    def __init__(self):
        self._racks = {}
        self._rack_order = []

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise CellarError(f"Rack '{name}' already exists")
        self._racks[name] = {}
        self._rack_order.append(name)

    def store(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if vintage not in self._racks[rack]:
            self._racks[rack][vintage] = 0
        self._racks[rack][vintage] += count

    def take(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if vintage not in self._racks[rack]:
            raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{rack}'")
        if self._racks[rack][vintage] < count:
            raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{rack}'")
        self._racks[rack][vintage] -= count

    def relocate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self._racks or to_rack not in self._racks:
            raise KeyError(f"One or both racks '{from_rack}' and '{to_rack}' do not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot relocate from and to the same rack")
        moved_count = 0
        for vintage, count in self._racks[from_rack].items():
            if from_rack not in self._racks:
                raise KeyError(f"Rack '{from_rack}' does not exist")
            if vintage not in self._racks[from_rack]:
                raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{from_rack}'")
            if self._racks[from_rack][vintage] < count:
                raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{from_rack}'")
            self._racks[from_rack][vintage] -= count
            if to_rack not in self._racks:
                raise KeyError(f"Rack '{to_rack}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if vintage not in self._racks[to_rack]:
                self._racks[to_rack][vintage] = 0
            self._racks[to_rack][vintage] += count
            moved_count += count
        return moved_count

    def decommission_rack(self, name: str, into: str) -> int:
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot decommission and move to the same rack")
        moved_count = 0
        for vintage, count in self._racks[name].items():
            if name not in self._racks:
                raise KeyError(f"Rack '{name}' does not exist")
            if vintage not in self._racks[name]:
                raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{name}'")
            if self._racks[name][vintage] < count:
                raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{name}'")
            self._racks[name][vintage] -= count
            if into not in self._racks:
                raise KeyError(f"Rack '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if vintage not in self._racks[into]:
                self._racks[into][vintage] = 0
            self._racks[into][vintage] += count
            moved_count += count
        del self._racks[name]
        self._rack_order.remove(name)
        return moved_count

    def get_count(self, rack: str, vintage: int) -> int:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self._racks[rack].get(vintage, 0)

    def get_vintages(self, rack: str) -> list[int]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self._racks[rack].keys())

    def get_racks(self) -> list[str]:
        return self._rack_order
