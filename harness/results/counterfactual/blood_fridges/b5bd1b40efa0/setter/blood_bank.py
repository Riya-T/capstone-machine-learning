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
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in new["fridges"][fridge]:
            new["fridges"][fridge][blood_type] = 0
        new["fridges"][fridge][blood_type] += count
        self._set_state(new)

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in new["fridges"]:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in new["fridges"][fridge]:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        if new["fridges"][fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        new["fridges"][fridge][blood_type] -= count
        self._set_state(new)

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        new = copy.deepcopy(self._state)
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer from and to the same fridge.")
        if from_fridge not in new["fridges"]:
            raise KeyError(f"Fridge '{from_fridge}' does not exist.")
        if to_fridge not in new["fridges"]:
            raise KeyError(f"Fridge '{to_fridge}' does not exist.")
        total_transferred = 0
        for blood_type, count in list(new["fridges"][from_fridge].items()):
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if from_fridge not in new["fridges"]:
                raise KeyError(f"Fridge '{from_fridge}' does not exist.")
            if blood_type not in new["fridges"][from_fridge]:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{from_fridge}'.")
            if new["fridges"][from_fridge][blood_type] < count:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{from_fridge}'.")
            new["fridges"][from_fridge][blood_type] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_fridge not in new["fridges"]:
                raise KeyError(f"Fridge '{to_fridge}' does not exist.")
            if blood_type not in new["fridges"][to_fridge]:
                new["fridges"][to_fridge][blood_type] = 0
            new["fridges"][to_fridge][blood_type] += count
            total_transferred += count
        self._set_state(new)
        return total_transferred

    def retire_fridge(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name == into:
            raise ValueError("Cannot retire and move to the same fridge.")
        if name not in new["fridges"]:
            raise KeyError(f"Fridge '{name}' does not exist.")
        if into not in new["fridges"]:
            raise KeyError(f"Fridge '{into}' does not exist.")
        total_transferred = 0
        for blood_type, count in list(new["fridges"][name].items()):
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if name not in new["fridges"]:
                raise KeyError(f"Fridge '{name}' does not exist.")
            if blood_type not in new["fridges"][name]:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{name}'.")
            if new["fridges"][name][blood_type] < count:
                raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{name}'.")
            new["fridges"][name][blood_type] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if into not in new["fridges"]:
                raise KeyError(f"Fridge '{into}' does not exist.")
            if blood_type not in new["fridges"][into]:
                new["fridges"][into][blood_type] = 0
            new["fridges"][into][blood_type] += count
            total_transferred += count
        del new["fridges"][name]
        self._set_state(new)
        return total_transferred

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self._state["fridges"]:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self._state["fridges"][fridge]:
            return 0
        return self._state["fridges"][fridge][blood_type]

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self._state["fridges"]:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self._state["fridges"][fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self._state["fridges"].keys())
