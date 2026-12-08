class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self._holds = {}

    def add_hold(self, name: str) -> None:
        if name in self._holds:
            raise CargoError(f"Hold '{name}' already exists")
        self._holds[name] = {}

    def load(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if cargo not in self._holds[hold]:
            self._holds[hold][cargo] = 0
        self._holds[hold][cargo] += count

    def unload(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        if cargo not in self._holds[hold]:
            raise NotEnoughCrates(f"No {cargo} in hold '{hold}'")
        if self._holds[hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough {cargo} in hold '{hold}'")
        self._holds[hold][cargo] -= count
        if self._holds[hold][cargo] == 0:
            del self._holds[hold][cargo]

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        if from_hold not in self._holds:
            raise KeyError(f"Hold '{from_hold}' is not in use")
        if to_hold not in self._holds:
            raise KeyError(f"Hold '{to_hold}' is not in use")
        if from_hold == to_hold:
            raise ValueError("Cannot shift to the same hold")
        count = 0
        for cargo, num in list(self._holds[from_hold].items()):
            if from_hold not in self._holds:
                raise KeyError(f"Hold '{from_hold}' is not in use")
            if cargo not in self._holds[from_hold]:
                raise NotEnoughCrates(f"No {cargo} in hold '{from_hold}'")
            if self._holds[from_hold][cargo] < num:
                raise NotEnoughCrates(f"Not enough {cargo} in hold '{from_hold}'")
            self._holds[from_hold][cargo] -= num
            if self._holds[from_hold][cargo] == 0:
                del self._holds[from_hold][cargo]
            if to_hold not in self._holds:
                raise KeyError(f"Hold '{to_hold}' is not in use")
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in self._holds[to_hold]:
                self._holds[to_hold][cargo] = 0
            self._holds[to_hold][cargo] += num
            count += num
        return count

    def seal_hold(self, name: str, into: str) -> int:
        if name not in self._holds:
            raise KeyError(f"Hold '{name}' is not in use")
        if into not in self._holds:
            raise KeyError(f"Hold '{into}' is not in use")
        if name == into:
            raise ValueError("Cannot seal into the same hold")
        count = 0
        for cargo, num in list(self._holds[name].items()):
            if name not in self._holds:
                raise KeyError(f"Hold '{name}' is not in use")
            if cargo not in self._holds[name]:
                raise NotEnoughCrates(f"No {cargo} in hold '{name}'")
            if self._holds[name][cargo] < num:
                raise NotEnoughCrates(f"Not enough {cargo} in hold '{name}'")
            self._holds[name][cargo] -= num
            if self._holds[name][cargo] == 0:
                del self._holds[name][cargo]
            if into not in self._holds:
                raise KeyError(f"Hold '{into}' is not in use")
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in self._holds[into]:
                self._holds[into][cargo] = 0
            self._holds[into][cargo] += num
            count += num
        del self._holds[name]
        return count

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        return self._holds[hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        return sorted(cargo for cargo in self._holds[hold])

    def get_holds(self) -> list[str]:
        return list(self._holds)
