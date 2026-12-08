import copy
class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self._state = {}
        self._state["holds"] = {}
        self._state["hold_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_hold(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["holds"]:
            raise CargoError(f"Hold '{name}' already exists")
        new["holds"][name] = {}
        new["hold_order"].append(name)
        self._set_state(new)

    def load(self, hold: str, cargo: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if hold not in new["holds"]:
            raise KeyError(f"Hold '{hold}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if cargo not in new["holds"][hold]:
            new["holds"][hold][cargo] = 0
        new["holds"][hold][cargo] += count
        self._set_state(new)

    def unload(self, hold: str, cargo: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if hold not in new["holds"]:
            raise KeyError(f"Hold '{hold}' does not exist")
        if cargo not in new["holds"][hold] or new["holds"][hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{hold}'")
        new["holds"][hold][cargo] -= count
        if new["holds"][hold][cargo] == 0:
            del new["holds"][hold][cargo]
        self._set_state(new)

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        new = copy.deepcopy(self._state)
        if from_hold not in new["holds"]:
            raise KeyError(f"Hold '{from_hold}' does not exist")
        if to_hold not in new["holds"]:
            raise KeyError(f"Hold '{to_hold}' does not exist")
        if from_hold == to_hold:
            raise ValueError("Cannot shift crates between the same hold")
        moved_crates = 0
        for cargo, count in list(new["holds"][from_hold].items()):
            if from_hold not in new["holds"]:
                raise KeyError(f"Hold '{from_hold}' does not exist")
            if cargo not in new["holds"][from_hold] or new["holds"][from_hold][cargo] < count:
                raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{from_hold}'")
            new["holds"][from_hold][cargo] -= count
            if new["holds"][from_hold][cargo] == 0:
                del new["holds"][from_hold][cargo]
            if to_hold not in new["holds"]:
                raise KeyError(f"Hold '{to_hold}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in new["holds"][to_hold]:
                new["holds"][to_hold][cargo] = 0
            new["holds"][to_hold][cargo] += count
            moved_crates += count
        self._set_state(new)
        return moved_crates

    def seal_hold(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["holds"]:
            raise KeyError(f"Hold '{name}' does not exist")
        if into not in new["holds"]:
            raise KeyError(f"Hold '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot seal a hold into itself")
        moved_crates = 0
        for cargo, count in list(new["holds"][name].items()):
            if name not in new["holds"]:
                raise KeyError(f"Hold '{name}' does not exist")
            if cargo not in new["holds"][name] or new["holds"][name][cargo] < count:
                raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{name}'")
            new["holds"][name][cargo] -= count
            if new["holds"][name][cargo] == 0:
                del new["holds"][name][cargo]
            if into not in new["holds"]:
                raise KeyError(f"Hold '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in new["holds"][into]:
                new["holds"][into][cargo] = 0
            new["holds"][into][cargo] += count
            moved_crates += count
        del new["holds"][name]
        new["hold_order"].remove(name)
        self._set_state(new)
        return moved_crates

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self._state["holds"]:
            raise KeyError(f"Hold '{hold}' does not exist")
        return self._state["holds"][hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self._state["holds"]:
            raise KeyError(f"Hold '{hold}' does not exist")
        return sorted(self._state["holds"][hold].keys())

    def get_holds(self) -> list[str]:
        return self._state["hold_order"]
