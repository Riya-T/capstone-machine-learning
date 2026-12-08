import copy
class DryingError(Exception):
    pass


class NotEnoughBundles(DryingError):
    pass


class DryingRoom:
    def __init__(self):
        self._state = {}
        self._state["racks"] = {}

    def _set_state(self, new):
        self._state = new

    def add_rack(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["racks"]:
            raise DryingError(f"Rack '{name}' already exists")
        new["racks"][name] = {}
        self._set_state(new)

    def hang(self, rack: str, herb: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if rack not in new["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if herb not in new["racks"][rack]:
            new["racks"][rack][herb] = 0
        new["racks"][rack][herb] += count
        self._set_state(new)

    def take_down(self, rack: str, herb: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if rack not in new["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in new["racks"][rack]:
            raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{rack}'")
        if new["racks"][rack][herb] < count:
            raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
        new["racks"][rack][herb] -= count
        if new["racks"][rack][herb] == 0:
            del new["racks"][rack][herb]
        self._set_state(new)

    def shift_all(self, from_rack: str, to_rack: str) -> int:
        new = copy.deepcopy(self._state)
        if from_rack not in new["racks"]:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in new["racks"]:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot shift bundles between the same rack")
        moved_count = 0
        for herb, count in list(new["racks"][from_rack].items()):
            if from_rack not in new["racks"]:
                raise KeyError(f"Rack '{from_rack}' does not exist")
            if herb not in new["racks"][from_rack]:
                raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{from_rack}'")
            if new["racks"][from_rack][herb] < count:
                raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{from_rack}'")
            new["racks"][from_rack][herb] -= count
            if new["racks"][from_rack][herb] == 0:
                del new["racks"][from_rack][herb]
            if to_rack not in new["racks"]:
                raise KeyError(f"Rack '{to_rack}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if herb not in new["racks"][to_rack]:
                new["racks"][to_rack][herb] = 0
            new["racks"][to_rack][herb] += count
            moved_count += count
        self._set_state(new)
        return moved_count

    def dismantle_rack(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["racks"]:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in new["racks"]:
            raise KeyError(f"Rack '{into}' does not exist")
        moved_count = 0
        for herb, count in list(new["racks"][name].items()):
            if name not in new["racks"]:
                raise KeyError(f"Rack '{name}' does not exist")
            if herb not in new["racks"][name]:
                raise NotEnoughBundles(f"No bundles of '{herb}' on rack '{name}'")
            if new["racks"][name][herb] < count:
                raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{name}'")
            new["racks"][name][herb] -= count
            if new["racks"][name][herb] == 0:
                del new["racks"][name][herb]
            if into not in new["racks"]:
                raise KeyError(f"Rack '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if herb not in new["racks"][into]:
                new["racks"][into][herb] = 0
            new["racks"][into][herb] += count
            moved_count += count
        del new["racks"][name]
        self._set_state(new)
        return moved_count

    def get_count(self, rack: str, herb: str) -> int:
        if rack not in self._state["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self._state["racks"][rack].get(herb, 0)

    def get_herbs(self, rack: str) -> list[str]:
        if rack not in self._state["racks"]:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self._state["racks"][rack].keys())

    def get_racks(self) -> list[str]:
        return list(self._state["racks"].keys())
