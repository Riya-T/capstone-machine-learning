class CellarError(Exception):
    pass


class NotEnoughBottles(CellarError):
    pass


class Cellar:
    def __init__(self):
        self.racks = {}
        self.rack_order = []

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise CellarError(f"Rack '{name}' already exists")
        self.racks[name] = {}
        self.rack_order.append(name)

    def store(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if vintage not in self.racks[rack]:
            self.racks[rack][vintage] = 0
        self.racks[rack][vintage] += count

    def take(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if vintage not in self.racks[rack]:
            raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{rack}'")
        if self.racks[rack][vintage] < count:
            raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{rack}'")
        self.racks[rack][vintage] -= count

    def relocate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self.racks or to_rack not in self.racks:
            raise KeyError(f"One or both racks '{from_rack}' and '{to_rack}' do not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot relocate from and to the same rack")
        moved_count = 0
        for vintage, count in self.racks[from_rack].items():
            self.take(from_rack, vintage, count)
            self.store(to_rack, vintage, count)
            moved_count += count
        return moved_count

    def decommission_rack(self, name: str, into: str) -> int:
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot decommission and move to the same rack")
        moved_count = 0
        for vintage, count in self.racks[name].items():
            self.take(name, vintage, count)
            self.store(into, vintage, count)
            moved_count += count
        del self.racks[name]
        self.rack_order.remove(name)
        return moved_count

    def get_count(self, rack: str, vintage: int) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(vintage, 0)

    def get_vintages(self, rack: str) -> list[int]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return self.rack_order
