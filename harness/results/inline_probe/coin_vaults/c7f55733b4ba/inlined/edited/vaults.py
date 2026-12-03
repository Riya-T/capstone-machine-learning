import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    _denominations = {1, 2, 5, 10, 20, 50, 100, 200}

    def __init__(self):
        self._vaults = {}
        self._history = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._history.append(('add_vault', name, copy.deepcopy(self._vaults)))
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._history.append(('deposit', vault, denomination, count, copy.deepcopy(self._vaults)))
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in {vault}")
        self._history.append(('withdraw', vault, denomination, count, copy.deepcopy(self._vaults)))
        self._vaults[vault][denomination] -= count
        if not self._vaults[vault][denomination]:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(from_vault)
        if to_vault not in self._vaults:
            raise KeyError(to_vault)
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate a vault into itself")
        total_count = 0
        self._history.append(('consolidate', from_vault, to_vault, copy.deepcopy(self._vaults)))
        for denomination, count in copy.copy(self._vaults[from_vault]).items():
            if from_vault not in self._vaults:
                raise KeyError(from_vault)
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if self._vaults[from_vault].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in {from_vault}')
            self._vaults[from_vault][denomination] -= count
            if not self._vaults[from_vault][denomination]:
                del self._vaults[from_vault][denomination]
            if to_vault not in self._vaults:
                raise KeyError(to_vault)
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            total_count += count
        return total_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(name)
        if into not in self._vaults:
            raise KeyError(into)
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        total_count = 0
        self._history.append(('close_vault', name, into, copy.deepcopy(self._vaults)))
        for denomination, count in copy.copy(self._vaults[name]).items():
            if name not in self._vaults:
                raise KeyError(name)
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if self._vaults[name].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in {name}')
            self._vaults[name][denomination] -= count
            if not self._vaults[name][denomination]:
                del self._vaults[name][denomination]
            if into not in self._vaults:
                raise KeyError(into)
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
            total_count += count
        del self._vaults[name]
        return total_count

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        operation, *args, state = self._history.pop()
        self._vaults = copy.deepcopy(state)

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(vault)
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(vault)
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())
