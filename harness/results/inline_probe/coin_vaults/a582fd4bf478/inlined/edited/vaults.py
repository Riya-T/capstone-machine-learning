import copy
from collections import deque


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._next_vault = 0
        self._history = deque()

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._vaults[name] = {}
        self._history.append(('add_vault', name, None, None))

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Invalid denomination {denomination!r}")
        if count <= 0:
            raise ValueError(f"Invalid count {count!r}")
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count
        self._history.append(('deposit', vault, denomination, count))

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Invalid denomination {denomination!r}")
        if count <= 0:
            raise ValueError(f"Invalid count {count!r}")
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]
        self._history.append(('withdraw', vault, denomination, count))

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault == to_vault:
            raise ValueError(f"Cannot consolidate from and to the same vault {from_vault!r}")
        if from_vault not in self._vaults:
            raise KeyError(f"Vault {from_vault!r} not found")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault {to_vault!r} not found")
        total = 0
        changes = []
        for denomination, count in copy.copy(self._vaults[from_vault]).items():
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Invalid denomination {denomination!r}')
            if count <= 0:
                raise ValueError(f'Invalid count {count!r}')
            if from_vault not in self._vaults:
                raise KeyError(f'Vault {from_vault!r} not found')
            if self._vaults[from_vault].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {from_vault!r}')
            self._vaults[from_vault][denomination] -= count
            if self._vaults[from_vault][denomination] == 0:
                del self._vaults[from_vault][denomination]
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Invalid denomination {denomination!r}')
            if count <= 0:
                raise ValueError(f'Invalid count {count!r}')
            if to_vault not in self._vaults:
                raise KeyError(f'Vault {to_vault!r} not found')
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            total += count
            changes.append((from_vault, to_vault, denomination, count))
        self._history.append(('consolidate', from_vault, to_vault, changes))
        return total

    def close_vault(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot close vault {name!r} into itself")
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} not found")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} not found")
        total = 0
        changes = []
        for denomination, count in copy.copy(self._vaults[name]).items():
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Invalid denomination {denomination!r}')
            if count <= 0:
                raise ValueError(f'Invalid count {count!r}')
            if name not in self._vaults:
                raise KeyError(f'Vault {name!r} not found')
            if self._vaults[name].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {name!r}')
            self._vaults[name][denomination] -= count
            if self._vaults[name][denomination] == 0:
                del self._vaults[name][denomination]
            if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
                raise ValueError(f'Invalid denomination {denomination!r}')
            if count <= 0:
                raise ValueError(f'Invalid count {count!r}')
            if into not in self._vaults:
                raise KeyError(f'Vault {into!r} not found')
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
            total += count
            changes.append((name, into, denomination, count))
        del self._vaults[name]
        self._history.append(('close_vault', name, into, changes))
        return total

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        operation, *args = self._history.pop()
        if operation == 'add_vault':
            name = args[0]
            del self._vaults[name]
        elif operation == 'deposit':
            vault, denomination, count = args
            if denomination in self._vaults[vault]:
                self._vaults[vault][denomination] -= count
                if self._vaults[vault][denomination] == 0:
                    del self._vaults[vault][denomination]
            else:
                self._vaults[vault][denomination] = 0
        elif operation == 'withdraw':
            vault, denomination, count = args
            self._vaults[vault][denomination] += count
        elif operation == 'consolidate':
            from_vault, to_vault, changes = args
            for from_vault, to_vault, denomination, count in changes:
                if denomination in self._vaults[from_vault]:
                    self._vaults[from_vault][denomination] += count
                else:
                    self._vaults[from_vault][denomination] = count
                if denomination in self._vaults[to_vault]:
                    self._vaults[to_vault][denomination] -= count
                    if self._vaults[to_vault][denomination] == 0:
                        del self._vaults[to_vault][denomination]
                else:
                    self._vaults[to_vault][denomination] = 0
        elif operation == 'close_vault':
            name, into, changes = args
            self._vaults[name] = {}
            for name, into, denomination, count in changes:
                if denomination in self._vaults[name]:
                    self._vaults[name][denomination] += count
                else:
                    self._vaults[name][denomination] = count
                if denomination in self._vaults[into]:
                    self._vaults[into][denomination] -= count
                    if self._vaults[into][denomination] == 0:
                        del self._vaults[into][denomination]
                else:
                    self._vaults[into][denomination] = 0

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())
