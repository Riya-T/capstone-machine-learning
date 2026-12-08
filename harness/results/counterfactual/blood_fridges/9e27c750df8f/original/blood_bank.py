class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self.fridges = {}
        self.fridge_order = []

    def add_fridge(self, name: str) -> None:
        if name in self.fridge_order:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self.fridge_order.append(name)
        self.fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            self.fridges[fridge][blood_type] = 0
        self.fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge] or self.fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self.fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge not in self.fridge_order or to_fridge not in self.fridge_order:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' do not exist.")
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        total_units = 0
        for blood_type, count in list(self.fridges[from_fridge].items()):
            self.take(from_fridge, blood_type, count)
            self.store(to_fridge, blood_type, count)
            total_units += count
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name not in self.fridge_order or into not in self.fridge_order:
            raise KeyError(f"One or both fridges '{name}' and '{into}' do not exist.")
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        total_units = 0
        for blood_type, count in self.fridges[name].items():
            self.take(name, blood_type, count)
            self.store(into, blood_type, count)
            total_units += count
        self.fridge_order.remove(name)
        del self.fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return self.fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self.fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return self.fridge_order
