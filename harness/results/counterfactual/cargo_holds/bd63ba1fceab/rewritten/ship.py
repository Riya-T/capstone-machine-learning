class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self._holds = {}
        self._hold_order = []

    def add_hold(self, name: str) -> None:
        if name in self._holds:
            raise CargoError(f"Hold '{name}' already exists")
        self._holds[name] = {}
        self._hold_order.append(name)

    def load(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if cargo not in self._holds[hold]:
            self._holds[hold][cargo] = 0
        self._holds[hold][cargo] += count

    def unload(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' does not exist")
        if cargo not in self._holds[hold] or self._holds[hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{hold}'")
        self._holds[hold][cargo] -= count
        if self._holds[hold][cargo] == 0:
            del self._holds[hold][cargo]

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        if from_hold not in self._holds:
            raise KeyError(f"Hold '{from_hold}' does not exist")
        if to_hold not in self._holds:
            raise KeyError(f"Hold '{to_hold}' does not exist")
        if from_hold == to_hold:
            raise ValueError("Cannot shift crates between the same hold")
        moved_crates = 0
        for cargo, count in list(self._holds[from_hold].items()):
            if from_hold not in self._holds:
                raise KeyError(f"Hold '{from_hold}' does not exist")
            if cargo not in self._holds[from_hold] or self._holds[from_hold][cargo] < count:
                raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{from_hold}'")
            self._holds[from_hold][cargo] -= count
            if self._holds[from_hold][cargo] == 0:
                del self._holds[from_hold][cargo]
            if to_hold not in self._holds:
                raise KeyError(f"Hold '{to_hold}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in self._holds[to_hold]:
                self._holds[to_hold][cargo] = 0
            self._holds[to_hold][cargo] += count
            moved_crates += count
        return moved_crates

    def seal_hold(self, name: str, into: str) -> int:
        if name not in self._holds:
            raise KeyError(f"Hold '{name}' does not exist")
        if into not in self._holds:
            raise KeyError(f"Hold '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot seal a hold into itself")
        moved_crates = 0
        for cargo, count in list(self._holds[name].items()):
            if name not in self._holds:
                raise KeyError(f"Hold '{name}' does not exist")
            if cargo not in self._holds[name] or self._holds[name][cargo] < count:
                raise NotEnoughCrates(f"Not enough crates of '{cargo}' in hold '{name}'")
            self._holds[name][cargo] -= count
            if self._holds[name][cargo] == 0:
                del self._holds[name][cargo]
            if into not in self._holds:
                raise KeyError(f"Hold '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if cargo not in self._holds[into]:
                self._holds[into][cargo] = 0
            self._holds[into][cargo] += count
            moved_crates += count
        del self._holds[name]
        self._hold_order.remove(name)
        return moved_crates

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' does not exist")
        return self._holds[hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self._holds:
            raise KeyError(f"Hold '{hold}' does not exist")
        return sorted(self._holds[hold].keys())

    def get_holds(self) -> list[str]:
        return self._hold_order
