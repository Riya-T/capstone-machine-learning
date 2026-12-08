import copy
class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self._state = {}
        self._state["holds"] = {}

    def _set_state(self, new):
        self._state = new

    def add_hold(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["holds"]:
            raise CargoError(f"Hold '{name}' already exists")
        new["holds"][name] = {}
        self._set_state(new)

    def load(self, hold: str, cargo: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if hold not in new["holds"]:
            raise KeyError(f"Hold '{hold}' is not in use")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if cargo not in new["holds"][hold]:
            new["holds"][hold][cargo] = 0
        new["holds"][hold][cargo] += count
        self._set_state(new)

    def unload(self, hold: str, cargo: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if hold not in new["holds"]:
            raise KeyError(f"Hold '{hold}' is not in use")
        if cargo not in new["holds"][hold]:
            raise NotEnoughCrates(f"No {cargo} in hold '{hold}'")
        if new["holds"][hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough {cargo} in hold '{hold}'")
        new["holds"][hold][cargo] -= count
        if new["holds"][hold][cargo] == 0:
            del new["holds"][hold][cargo]
        self._set_state(new)

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        new = copy.deepcopy(self._state)
        if from_hold not in new["holds"]:
            raise KeyError(f"Hold '{from_hold}' is not in use")
        if to_hold not in new["holds"]:
            raise KeyError(f"Hold '{to_hold}' is not in use")
        if from_hold == to_hold:
            raise ValueError("Cannot shift to the same hold")
        count = 0
        for cargo, num in list(new["holds"][from_hold].items()):
            if from_hold not in new["holds"]:
                raise KeyError(f"Hold '{from_hold}' is not in use")
            if cargo not in new["holds"][from_hold]:
                raise NotEnoughCrates(f"No {cargo} in hold '{from_hold}'")
            if new["holds"][from_hold][cargo] < num:
                raise NotEnoughCrates(f"Not enough {cargo} in hold '{from_hold}'")
            new["holds"][from_hold][cargo] -= num
            if new["holds"][from_hold][cargo] == 0:
                del new["holds"][from_hold][cargo]
            if to_hold not in new["holds"]:
                raise KeyError(f"Hold '{to_hold}' is not in use")
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in new["holds"][to_hold]:
                new["holds"][to_hold][cargo] = 0
            new["holds"][to_hold][cargo] += num
            count += num
        self._set_state(new)
        return count

    def seal_hold(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["holds"]:
            raise KeyError(f"Hold '{name}' is not in use")
        if into not in new["holds"]:
            raise KeyError(f"Hold '{into}' is not in use")
        if name == into:
            raise ValueError("Cannot seal into the same hold")
        count = 0
        for cargo, num in list(new["holds"][name].items()):
            if name not in new["holds"]:
                raise KeyError(f"Hold '{name}' is not in use")
            if cargo not in new["holds"][name]:
                raise NotEnoughCrates(f"No {cargo} in hold '{name}'")
            if new["holds"][name][cargo] < num:
                raise NotEnoughCrates(f"Not enough {cargo} in hold '{name}'")
            new["holds"][name][cargo] -= num
            if new["holds"][name][cargo] == 0:
                del new["holds"][name][cargo]
            if into not in new["holds"]:
                raise KeyError(f"Hold '{into}' is not in use")
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in new["holds"][into]:
                new["holds"][into][cargo] = 0
            new["holds"][into][cargo] += num
            count += num
        del new["holds"][name]
        self._set_state(new)
        return count

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self._state["holds"]:
            raise KeyError(f"Hold '{hold}' is not in use")
        return self._state["holds"][hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self._state["holds"]:
            raise KeyError(f"Hold '{hold}' is not in use")
        return sorted(cargo for cargo in self._state["holds"][hold])

    def get_holds(self) -> list[str]:
        return list(self._state["holds"])
