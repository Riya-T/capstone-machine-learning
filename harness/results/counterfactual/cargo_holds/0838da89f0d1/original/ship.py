class CargoError(Exception):
    pass


class NotEnoughCrates(CargoError):
    pass


class Ship:
    def __init__(self):
        self.holds = {}

    def add_hold(self, name: str) -> None:
        if name in self.holds:
            raise CargoError(f"Hold '{name}' already exists")
        self.holds[name] = {}

    def load(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if cargo not in self.holds[hold]:
            self.holds[hold][cargo] = 0
        self.holds[hold][cargo] += count

    def unload(self, hold: str, cargo: str, count: int) -> None:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        if cargo not in self.holds[hold]:
            raise NotEnoughCrates(f"No {cargo} in hold '{hold}'")
        if self.holds[hold][cargo] < count:
            raise NotEnoughCrates(f"Not enough {cargo} in hold '{hold}'")
        self.holds[hold][cargo] -= count
        if self.holds[hold][cargo] == 0:
            del self.holds[hold][cargo]

    def shift_all(self, from_hold: str, to_hold: str) -> int:
        if from_hold not in self.holds:
            raise KeyError(f"Hold '{from_hold}' is not in use")
        if to_hold not in self.holds:
            raise KeyError(f"Hold '{to_hold}' is not in use")
        if from_hold == to_hold:
            raise ValueError("Cannot shift to the same hold")
        count = 0
        for cargo, num in list(self.holds[from_hold].items()):
            self.unload(from_hold, cargo, num)
            self.load(to_hold, cargo, num)
            count += num
        return count

    def seal_hold(self, name: str, into: str) -> int:
        if name not in self.holds:
            raise KeyError(f"Hold '{name}' is not in use")
        if into not in self.holds:
            raise KeyError(f"Hold '{into}' is not in use")
        if name == into:
            raise ValueError("Cannot seal into the same hold")
        count = 0
        for cargo, num in list(self.holds[name].items()):
            self.unload(name, cargo, num)
            self.load(into, cargo, num)
            count += num
        del self.holds[name]
        return count

    def get_count(self, hold: str, cargo: str) -> int:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        return self.holds[hold].get(cargo, 0)

    def get_cargo(self, hold: str) -> list[str]:
        if hold not in self.holds:
            raise KeyError(f"Hold '{hold}' is not in use")
        return sorted(cargo for cargo in self.holds[hold])

    def get_holds(self) -> list[str]:
        return list(self.holds)
