import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._history = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._record_state()
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Denomination {denomination!r} is not accepted")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        self._record_state()
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in self._vaults[vault]:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        if self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        self._record_state()
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(f"Vault {from_vault!r} does not exist")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault {to_vault!r} does not exist")
        if from_vault == to_vault:
            raise ValueError(f"Cannot consolidate {from_vault!r} into itself")
        moved = 0
        self._record_state()
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            if from_vault not in self._vaults:
                raise KeyError(f'Vault {from_vault!r} does not exist')
            if denomination not in self._vaults[from_vault]:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {from_vault!r}')
            if count <= 0:
                raise ValueError(f'Count {count!r} must be greater than 0')
            if self._vaults[from_vault][denomination] < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {from_vault!r}')
            self._vaults[from_vault][denomination] -= count
            if self._vaults[from_vault][denomination] == 0:
                del self._vaults[from_vault][denomination]
            if to_vault not in self._vaults:
                raise KeyError(f'Vault {to_vault!r} does not exist')
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Denomination {denomination!r} is not accepted')
            if count <= 0:
                raise ValueError(f'Count {count!r} must be greater than 0')
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            moved += count
        return moved

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close {name!r} into itself")
        moved = 0
        self._record_state()
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            if name not in self._vaults:
                raise KeyError(f'Vault {name!r} does not exist')
            if denomination not in self._vaults[name]:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {name!r}')
            if count <= 0:
                raise ValueError(f'Count {count!r} must be greater than 0')
            if self._vaults[name][denomination] < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {name!r}')
            self._vaults[name][denomination] -= count
            if self._vaults[name][denomination] == 0:
                del self._vaults[name][denomination]
            if into not in self._vaults:
                raise KeyError(f'Vault {into!r} does not exist')
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Denomination {denomination!r} is not accepted')
            if count <= 0:
                raise ValueError(f'Count {count!r} must be greater than 0')
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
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
        state = self._history.pop()
        self._vaults = state['vaults']

    def _record_state(self):
        self._history.append({'vaults': copy.deepcopy(self._vaults)})
