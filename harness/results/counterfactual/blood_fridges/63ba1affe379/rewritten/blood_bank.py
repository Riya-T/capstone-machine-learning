class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self._fridges = {}

    def add_fridge(self, name: str) -> None:
        if name in self._fridges:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self._fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self._fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in self._fridges[fridge]:
            self._fridges[fridge][blood_type] = 0
        self._fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self._fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in self._fridges[fridge] or self._fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self._fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        if from_fridge not in self._fridges or to_fridge not in self._fridges:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' not found.")
        total_units = sum(self._fridges[from_fridge].values())
        for blood_type, count in self._fridges[from_fridge].items():
            self._fridges[to_fridge][blood_type] = self._fridges[to_fridge].get(blood_type, 0) + count
        self._fridges[from_fridge].clear()
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        if name not in self._fridges or into not in self._fridges:
            raise KeyError(f"One or both fridges '{name}' and '{into}' not found.")
        total_units = sum(self._fridges[name].values())
        for blood_type, count in self._fridges[name].items():
            self._fridges[into][blood_type] = self._fridges[into].get(blood_type, 0) + count
        self._fridges[name].clear()
        del self._fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self._fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return self._fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self._fridges:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return sorted(self._fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self._fridges.keys())
