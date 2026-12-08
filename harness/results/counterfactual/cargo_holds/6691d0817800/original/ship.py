class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self.holds = {}
        self.hold_order = []

    def add_hold(self, name: str) -> None:
        if name in self.holds:
            raise CargoError(f"Hold '{name}' already exists.")
        self.holds[name] = {}
        self.hold_order.append(name)

    def load(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use.")
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if cargo not in self.holds[hold]:
            self.holds[hold][cargo] = 0
        self.holds[hold][cargo] += count

    def unload(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use.")
        if cargo not in self.holds[hold]:
            raise NotEnoughCrates(f"Hold '{hold}' has no '{cargo}' crates.")
        if self.holds[hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough '{cargo}' crates in hold '{hold}'.")
        self.holds[hold][cargo] -= count

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        if from_hold not in self.holds:
            raise KeyError(f"Hold '{from_hold}' is not in use.")
        if to_hold not in self.holds:
            raise KeyError(f"Hold '{to_hold}' is not in use.")
        if from_hold == to_hold:
            raise ValueError("Cannot shift crates to the same hold.")
        moved_count = 0
        for cargo, count in list(self.holds[from_hold].items()):
            self.unload(from_hold, cargo, count)
            self.load(to_hold, cargo, count)
            moved_count += count
        return moved_count

    def seal_hold(self, name: str, into: str) -> int:
        if name not in self.holds:
            raise KeyError(f"Hold '{name}' is not in use.")
        if into not in self.holds:
            raise KeyError(f"Hold '{into}' is not in use.")
        if name == into:
            raise ValueError("Cannot seal a hold into itself.")
        moved_count = 0
        for cargo, count in list(self.holds[name].items()):
            self.unload(name, cargo, count)
            self.load(into, cargo, count)
            moved_count += count
        del self.holds[name]
        self.hold_order.remove(name)
        return moved_count

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use.")
        return self.holds[hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use.")
        return sorted(cargo for cargo in self.holds[hold] if self.holds[hold][cargo] > 0)

    def get_holds(self) -> list[str]:
        return self.hold_order
