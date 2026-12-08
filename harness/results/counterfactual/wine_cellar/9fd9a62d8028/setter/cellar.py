import copy
class CellarError(Exception):
    pass


class NotEnoughBottles(CellarError):
    pass


class Cellar:
    def __init__(self):
        self._state = {}
        self._state["racks"] = {}
        self._state["rack_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_rack(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["racks"]:
            raise CellarError(f"Rack '{name}' already exists")
        new["racks"][name] = {}
        new["rack_order"].append(name)
        self._set_state(new)

    def store(self, rack: str, vintage: int, count: int) -> None:
        new = copy.deepcopy(self._state)
        if rack not in new["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if vintage not in new["racks"][rack]:
            new["racks"][rack][vintage] = 0
        new["racks"][rack][vintage] += count
        self._set_state(new)

    def take(self, rack: str, vintage: int, count: int) -> None:
        new = copy.deepcopy(self._state)
        if rack not in new["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        if vintage not in new["racks"][rack] or new["racks"][rack][vintage] < count:
            raise NotEnoughBottles(f"Not enough bottles of '{vintage}' on rack '{rack}'")
        new["racks"][rack][vintage] -= count
        if new["racks"][rack][vintage] == 0:
            del new["racks"][rack][vintage]
        self._set_state(new)

    def relocate_all(self, from_rack: str, to_rack: str) -> int:
        new = copy.deepcopy(self._state)
        if from_rack not in new["racks"]:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in new["racks"]:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot relocate to the same rack")
        moved_count = 0
        for vintage, count in list(new["racks"][from_rack].items()):
            if from_rack not in new["racks"]:
                raise KeyError(f"Rack '{from_rack}' does not exist")
            if vintage not in new["racks"][from_rack] or new["racks"][from_rack][vintage] < count:
                raise NotEnoughBottles(f"Not enough bottles of '{vintage}' on rack '{from_rack}'")
            new["racks"][from_rack][vintage] -= count
            if new["racks"][from_rack][vintage] == 0:
                del new["racks"][from_rack][vintage]
            if to_rack not in new["racks"]:
                raise KeyError(f"Rack '{to_rack}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if vintage not in new["racks"][to_rack]:
                new["racks"][to_rack][vintage] = 0
            new["racks"][to_rack][vintage] += count
            moved_count += count
        self._set_state(new)
        return moved_count

    def decommission_rack(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["racks"]:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in new["racks"]:
            raise KeyError(f"Rack '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot decommission to the same rack")
        moved_count = 0
        for vintage, count in list(new["racks"][name].items()):
            if name not in new["racks"]:
                raise KeyError(f"Rack '{name}' does not exist")
            if vintage not in new["racks"][name] or new["racks"][name][vintage] < count:
                raise NotEnoughBottles(f"Not enough bottles of '{vintage}' on rack '{name}'")
            new["racks"][name][vintage] -= count
            if new["racks"][name][vintage] == 0:
                del new["racks"][name][vintage]
            if into not in new["racks"]:
                raise KeyError(f"Rack '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if vintage not in new["racks"][into]:
                new["racks"][into][vintage] = 0
            new["racks"][into][vintage] += count
            moved_count += count
        del new["racks"][name]
        new["rack_order"].remove(name)
        self._set_state(new)
        return moved_count

    def get_count(self, rack: str, vintage: int) -> int:
        if rack not in self._state["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self._state["racks"][rack].get(vintage, 0)

    def get_vintages(self, rack: str) -> list[int]:
        if rack not in self._state["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self._state["racks"][rack].keys())

    def get_racks(self) -> list[str]:
        return self._state["rack_order"]
