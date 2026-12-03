import copy

class VaultError(Exception):
    pass

class NotEnoughCoins(VaultError):
    pass

class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self._history = []

    def add_vault(self, name):
        if name in self._vaults:
            raise VaultError(f'Vault {name!r} already exists')
        self._history.append(('add_vault', name, None))
        self._vaults[name] = {}

    def deposit(self, vault, denomination, count):
        self._deposit(vault, denomination, count)
        self._history.append(('deposit', vault, denomination, count))

    def _deposit(self, vault, denomination, count):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')
        if count <= 0:
            raise ValueError('Count must be greater than 0')
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault, denomination, count):
        self._withdraw(vault, denomination, count)
        self._history.append(('withdraw', vault, denomination, count))

    def _withdraw(self, vault, denomination, count):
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
        from_vault_copy = copy.deepcopy(self._vaults[from_vault])
        for denomination, count in from_vault_copy.items():
            self._withdraw(from_vault, denomination, count)
            self._deposit(to_vault, denomination, count)
            moved += count
        self._history.append(('consolidate', from_vault, to_vault, from_vault_copy))
        return moved

    def close_vault(self, name, into):
        if name not in self._vaults:
            raise KeyError(f'Vault {name!r} does not exist')
        if into not in self._vaults:
            raise KeyError(f'Vault {into!r} does not exist')
        if name == into:
            raise ValueError('Cannot close a vault into itself')
        moved = 0
        vault_copy = copy.deepcopy(self._vaults[name])
        for denomination, count in vault_copy.items():
            self._withdraw(name, denomination, count)
            self._deposit(into, denomination, count)
            moved += count
        del self._vaults[name]
        self._history.append(('close_vault', name, into, vault_copy))
        return moved

    def undo(self):
        if not self._history:
            raise VaultError("Nothing to undo")
        action, *args = self._history.pop()
        if action == 'add_vault':
            name = args[0]
            del self._vaults[name]
        elif action == 'deposit':
            vault, denomination, count = args
            self._withdraw(vault, denomination, count)
        elif action == 'withdraw':
            vault, denomination, count = args
            self._deposit(vault, denomination, count)
        elif action == 'consolidate':
            from_vault, to_vault, from_vault_copy = args
            for denomination, count in from_vault_copy.items():
                self._withdraw(to_vault, denomination, count)
                self._deposit(from_vault, denomination, count)
        elif action == 'close_vault':
            name, into, vault_copy = args
            self._vaults[name] = vault_copy
            for denomination, count in vault_copy.items():
                self._withdraw(into, denomination, count)
                self._deposit(name, denomination, count)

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
