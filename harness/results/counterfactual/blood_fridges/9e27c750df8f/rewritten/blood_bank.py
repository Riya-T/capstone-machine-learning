class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self._fridges = {}
        self._fridge_order = []

    def add_fridge(self, name: str) -> None:
        if name in self._fridge_order:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self._fridge_order.append(name)
        self._fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self._fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self._fridges[fridge]:
            self._fridges[fridge][blood_type] = 0
        self._fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self._fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self._fridges[fridge] or self._fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self._fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge not in self._fridge_order or to_fridge not in self._fridge_order:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' do not exist.")
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        total_units = 0
        for blood_type, count in list(self._fridges[from_fridge].items()):
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if from_fridge not in self._fridge_order:
                raise KeyError(f"Fridge '{from_fridge}' does not exist.")
            if blood_type not in self._fridges[from_fridge] or self._fridges[from_fridge][blood_type] < count:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{from_fridge}'.")
            self._fridges[from_fridge][blood_type] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_fridge not in self._fridge_order:
                raise KeyError(f"Fridge '{to_fridge}' does not exist.")
            if blood_type not in self._fridges[to_fridge]:
                self._fridges[to_fridge][blood_type] = 0
            self._fridges[to_fridge][blood_type] += count
            total_units += count
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name not in self._fridge_order or into not in self._fridge_order:
            raise KeyError(f"One or both fridges '{name}' and '{into}' do not exist.")
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        total_units = 0
        for blood_type, count in self._fridges[name].items():
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if name not in self._fridge_order:
                raise KeyError(f"Fridge '{name}' does not exist.")
            if blood_type not in self._fridges[name] or self._fridges[name][blood_type] < count:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{name}'.")
            self._fridges[name][blood_type] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if into not in self._fridge_order:
                raise KeyError(f"Fridge '{into}' does not exist.")
            if blood_type not in self._fridges[into]:
                self._fridges[into][blood_type] = 0
            self._fridges[into][blood_type] += count
            total_units += count
        self._fridge_order.remove(name)
        del self._fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self._fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return self._fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self._fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self._fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return self._fridge_order
