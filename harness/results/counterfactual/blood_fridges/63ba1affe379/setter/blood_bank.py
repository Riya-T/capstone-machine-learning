import copy
class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self._state = {}
        self._state["fridges"] = {}

    def _set_state(self, new):
        self._state = new

    def add_fridge(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["fridges"]:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        new["fridges"][name] = {}
        self._set_state(new)

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in new["fridges"]:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in new["fridges"][fridge]:
            new["fridges"][fridge][blood_type] = 0
        new["fridges"][fridge][blood_type] += count
        self._set_state(new)

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in new["fridges"]:
            raise KeyError(f"Fridge '{fridge}' not found.")
        if blood_type not in new["fridges"][fridge] or new["fridges"][fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        new["fridges"][fridge][blood_type] -= count
        self._set_state(new)

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        new = copy.deepcopy(self._state)
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        if from_fridge not in new["fridges"] or to_fridge not in new["fridges"]:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' not found.")
        total_units = sum(new["fridges"][from_fridge].values())
        for blood_type, count in new["fridges"][from_fridge].items():
            new["fridges"][to_fridge][blood_type] = new["fridges"][to_fridge].get(blood_type, 0) + count
        new["fridges"][from_fridge].clear()
        self._set_state(new)
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        if name not in new["fridges"] or into not in new["fridges"]:
            raise KeyError(f"One or both fridges '{name}' and '{into}' not found.")
        total_units = sum(new["fridges"][name].values())
        for blood_type, count in new["fridges"][name].items():
            new["fridges"][into][blood_type] = new["fridges"][into].get(blood_type, 0) + count
        new["fridges"][name].clear()
        del new["fridges"][name]
        self._set_state(new)
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self._state["fridges"]:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return self._state["fridges"][fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self._state["fridges"]:
            raise KeyError(f"Fridge '{fridge}' not found.")
        return sorted(self._state["fridges"][fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self._state["fridges"].keys())
