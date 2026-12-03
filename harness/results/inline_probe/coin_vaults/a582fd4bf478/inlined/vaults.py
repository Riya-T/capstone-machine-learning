import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._next_vault = 0

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Invalid denomination {denomination!r}")
        if count <= 0:
            raise ValueError(f"Invalid count {count!r}")
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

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

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault == to_vault:
            raise ValueError(f"Cannot consolidate from and to the same vault {from_vault!r}")
        if from_vault not in self._vaults:
            raise KeyError(f"Vault {from_vault!r} not found")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault {to_vault!r} not found")
        total = 0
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
        return total

    def close_vault(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot close vault {name!r} into itself")
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} not found")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} not found")
        total = 0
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
        del self._vaults[name]
        return total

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
