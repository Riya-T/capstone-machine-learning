import copy

class VaultError(Exception):
    pass

class NotEnoughCoins(VaultError):
    pass

class Vaults:
    def __init__(self):
        self._vaults = {}
        self._history = []
        self._redo_stack = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._record_state()
        self._vaults[name] = {}

    def _record_state(self):
        self._history.append((copy.deepcopy(self._vaults), copy.deepcopy(list(self._vaults.keys()))))
        self._redo_stack.clear()

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._deposit(vault, denomination, count)
        self._record_state()

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Denomination {denomination!r} is not accepted")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._withdraw(vault, denomination, count)
        self._record_state()

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in self._vaults[vault]:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        if self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        moved = self._consolidate(from_vault, to_vault)
        self._record_state()
        return moved

    def _consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(f"Vault {from_vault!r} does not exist")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault {to_vault!r} does not exist")
        if from_vault == to_vault:
            raise ValueError(f"Cannot consolidate {from_vault!r} into itself")
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            self._withdraw(from_vault, denomination, count)
            self._deposit(to_vault, denomination, count)
            moved += count
        return moved

    def close_vault(self, name: str, into: str) -> int:
        moved = self._close_vault(name, into)
        self._record_state()
        return moved

    def _close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close {name!r} into itself")
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            self._withdraw(name, denomination, count)
            self._deposit(into, denomination, count)
            moved += count
        del self._vaults[name]
        return moved

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        previous_vaults, previous_order = self._history.pop()
        self._redo_stack.append((copy.deepcopy(self._vaults), copy.deepcopy(list(self._vaults.keys()))))
        self._vaults = previous_vaults
        # Restore the order of vaults
        current_order = list(self._vaults.keys())
        for current_name, previous_name in zip(current_order, previous_order):
            if current_name != previous_name:
                self._vaults[current_name], self._vaults[previous_name] = self._vaults[previous_name], self._vaults[current_name]
