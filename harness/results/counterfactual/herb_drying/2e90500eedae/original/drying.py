class DryingError(Exception):
    pass


class NotEnoughBundles(DryingError):
    pass


class DryingRoom:
    def __init__(self):
        self.racks = {}
        self.rack_order = []

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise DryingError(f"Rack '{name}' already exists")
        self.racks[name] = {}
        self.rack_order.append(name)

    def hang(self, rack: str, herb: str, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if herb not in self.racks[rack]:
            self.racks[rack][herb] = 0
        self.racks[rack][herb] += count

    def take_down(self, rack: str, herb: str, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in self.racks[rack] or self.racks[rack][herb] < count:
            raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
        self.racks[rack][herb] -= count
        if self.racks[rack][herb] == 0:
            del self.racks[rack][herb]

    def shift_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self.racks or to_rack not in self.racks:
            raise KeyError(f"One or both racks '{from_rack}' and '{to_rack}' do not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot shift bundles to the same rack")
        moved_count = 0
        for herb, count in list(self.racks[from_rack].items()):
            self.take_down(from_rack, herb, count)
            self.hang(to_rack, herb, count)
            moved_count += count
        return moved_count

    def dismantle_rack(self, name: str, into: str) -> int:
        if name not in self.racks or into not in self.racks:
            raise KeyError(f"One or both racks '{name}' and '{into}' do not exist")
        moved_count = 0
        for herb, count in list(self.racks[name].items()):
            self.take_down(name, herb, count)
            self.hang(into, herb, count)
            moved_count += count
        del self.racks[name]
        self.rack_order.remove(name)
        return moved_count

    def get_count(self, rack: str, herb: str) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(herb, 0)

    def get_herbs(self, rack: str) -> list[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return self.rack_order
