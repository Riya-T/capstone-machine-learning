import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}

    def add_vault(self, name):
        if name in self._vaults:
            raise VaultError(f'Vault {name!r} already exists')
        self._vaults[name] = {}

    def deposit(self, vault, denomination, count):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')
        if count <= 0:
            raise ValueError('Count must be greater than 0')
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault, denomination, count):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')
        if count <= 0:
            raise ValueError('Count must be greater than 0')
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f'Not enough coins of denomination {denomination} in vault {vault!r}')
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault, to_vault):
        if from_vault not in self._vaults:
            raise KeyError(f'Vault {from_vault!r} does not exist')
        if to_vault not in self._vaults:
            raise KeyError(f'Vault {to_vault!r} does not exist')
        if from_vault == to_vault:
            raise ValueError('Cannot consolidate a vault into itself')
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            if from_vault not in self._vaults:
                raise KeyError(f'Vault {from_vault!r} does not exist')
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} is not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if self._vaults[from_vault].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough coins of denomination {denomination} in vault {from_vault!r}')
            self._vaults[from_vault][denomination] -= count
            if self._vaults[from_vault][denomination] == 0:
                del self._vaults[from_vault][denomination]
            if to_vault not in self._vaults:
                raise KeyError(f'Vault {to_vault!r} does not exist')
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} is not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            moved += count
        return moved

    def close_vault(self, name, into):
        if name not in self._vaults:
            raise KeyError(f'Vault {name!r} does not exist')
        if into not in self._vaults:
            raise KeyError(f'Vault {into!r} does not exist')
        if name == into:
            raise ValueError('Cannot close a vault into itself')
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            if name not in self._vaults:
                raise KeyError(f'Vault {name!r} does not exist')
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} is not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if self._vaults[name].get(denomination, 0) < count:
                raise NotEnoughCoins(f'Not enough coins of denomination {denomination} in vault {name!r}')
            self._vaults[name][denomination] -= count
            if self._vaults[name][denomination] == 0:
                del self._vaults[name][denomination]
            if into not in self._vaults:
                raise KeyError(f'Vault {into!r} does not exist')
            if denomination not in self._denominations:
                raise ValueError(f'Denomination {denomination} is not accepted')
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
            moved += count
        del self._vaults[name]
        return moved

    def get_count(self, vault, denomination):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        return sorted(self._vaults[vault])

    def get_vaults(self):
        return list(self._vaults)
