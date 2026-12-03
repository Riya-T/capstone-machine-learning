import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    _denominations = (1, 2, 5, 10, 20, 50, 100, 200)

    def __init__(self):
        self._vaults = {}
        self._history = []
        self._redo_stack = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._record_state()
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._record_state()
        self._deposit(vault, denomination, count)

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._record_state()
        self._withdraw(vault, denomination, count)

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        if denomination not in self._vaults[vault] or self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault == to_vault:
            raise ValueError(f"Cannot consolidate {from_vault!r} into itself")
        self._record_state()
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            self._withdraw(from_vault, denomination, count)
            self._deposit(to_vault, denomination, count)
            moved += count
        return moved

    def close_vault(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot close {name!r} into itself")
        self._record_state()
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            self._withdraw(name, denomination, count)
            self._deposit(into, denomination, count)
            moved += count
        del self._vaults[name]
        return moved

    def get_count(self, vault: str, denomination: int) -> int:
        self._check_vault(vault)
        self._check_denomination(denomination)
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        self._check_vault(vault)
        return sorted(self._vaults[vault])

    def get_vaults(self) -> list[str]:
        return list(self._vaults)

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        state = self._history.pop()
        self._redo_stack.append(copy.deepcopy(self._vaults))
        self._vaults = state

    def _record_state(self) -> None:
        self._history.append(copy.deepcopy(self._vaults))
        self._redo_stack.clear()

    def _check_vault(self, vault: str) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")

    def _check_denomination(self, denomination: int) -> None:
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")

    def _check_count(self, count: int) -> None:
        if count <= 0:
            raise ValueError(f"Count {count} must be greater than 0")
