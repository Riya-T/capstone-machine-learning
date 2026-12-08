class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self.fridges = {}

    def add_fridge(self, name: str) -> None:
        if name in self.fridges:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self.fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in self.fridges[fridge]:
            self.fridges[fridge][blood_type] = 0
        self.fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in self.fridges[fridge] or self.fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self.fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        if from_fridge not in self.fridges or to_fridge not in self.fridges:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' not found.")
        total_units = sum(self.fridges[from_fridge].values())
        for blood_type, count in self.fridges[from_fridge].items():
            self.fridges[to_fridge][blood_type] = self.fridges[to_fridge].get(blood_type, 0) + count
        self.fridges[from_fridge].clear()
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        if name not in self.fridges or into not in self.fridges:
            raise KeyError(f"One or both fridges '{name}' and '{into}' not found.")
        total_units = sum(self.fridges[name].values())
        for blood_type, count in self.fridges[name].items():
            self.fridges[into][blood_type] = self.fridges[into].get(blood_type, 0) + count
        self.fridges[name].clear()
        del self.fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return self.fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return sorted(self.fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self.fridges.keys())
