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
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            self.fridges[fridge][blood_type] = 0
        self.fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        if self.fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self.fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer to the same fridge.")
        if from_fridge not in self.fridges:
            raise KeyError(f"Fridge '{from_fridge}' does not exist.")
        if to_fridge not in self.fridges:
            raise KeyError(f"Fridge '{to_fridge}' does not exist.")
        total_units = 0
        for blood_type, count in list(self.fridges[from_fridge].items()):
            total_units += count
            self.take(from_fridge, blood_type, count)
            self.store(to_fridge, blood_type, count)
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot retire to the same fridge.")
        if name not in self.fridges:
            raise KeyError(f"Fridge '{name}' does not exist.")
        if into not in self.fridges:
            raise KeyError(f"Fridge '{into}' does not exist.")
        total_units = 0
        for blood_type, count in list(self.fridges[name].items()):
            total_units += count
            self.take(name, blood_type, count)
            self.store(into, blood_type, count)
        del self.fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return self.fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self.fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self.fridges.keys())
