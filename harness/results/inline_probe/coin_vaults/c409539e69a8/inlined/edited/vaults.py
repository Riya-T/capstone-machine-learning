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
        self._history.append(('add_vault', name, copy.deepcopy(self._vaults)))
        self._vaults[name] = {}

    def deposit(self, vault, denomination, count):
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        self._history.append(('deposit', vault, denomination, count, copy.deepcopy(self._vaults)))
        self._vaults[vault].setdefault(denomination, 0)
        self._vaults[vault][denomination] += count

    def withdraw(self, vault, denomination, count):
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        if denomination not in self._vaults[vault] or self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f'Not enough {denomination} coins in vault {vault!r}')
        self._history.append(('withdraw', vault, denomination, count, copy.deepcopy(self._vaults)))
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault, to_vault):
        self._check_vault(from_vault)
        self._check_vault(to_vault)
        if from_vault == to_vault:
            raise ValueError('Cannot consolidate a vault into itself')
        moved = 0
        for denomination, count in list(self._vaults[from_vault].items()):
            self._check_vault(from_vault)
            self._check_denomination(denomination)
            self._check_count(count)
            if denomination not in self._vaults[from_vault] or self._vaults[from_vault][denomination] < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {from_vault!r}')
            self._vaults[from_vault][denomination] -= count
            if self._vaults[from_vault][denomination] == 0:
                del self._vaults[from_vault][denomination]
            self._check_vault(to_vault)
            self._check_denomination(denomination)
            self._check_count(count)
            self._vaults[to_vault].setdefault(denomination, 0)
            self._vaults[to_vault][denomination] += count
            moved += count
        self._history.append(('consolidate', from_vault, to_vault, moved, copy.deepcopy(self._vaults)))
        return moved

    def close_vault(self, name, into):
        self._check_vault(name)
        self._check_vault(into)
        if name == into:
            raise ValueError('Cannot close a vault into itself')
        moved = 0
        for denomination, count in list(self._vaults[name].items()):
            self._check_vault(name)
            self._check_denomination(denomination)
            self._check_count(count)
            if denomination not in self._vaults[name] or self._vaults[name][denomination] < count:
                raise NotEnoughCoins(f'Not enough {denomination} coins in vault {name!r}')
            self._vaults[name][denomination] -= count
            if self._vaults[name][denomination] == 0:
                del self._vaults[name][denomination]
            self._check_vault(into)
            self._check_denomination(denomination)
            self._check_count(count)
            self._vaults[into].setdefault(denomination, 0)
            self._vaults[into][denomination] += count
            moved += count
        del self._vaults[name]
        self._history.append(('close_vault', name, into, moved, copy.deepcopy(self._vaults)))
        return moved

    def undo(self):
        if not self._history:
            raise VaultError('Nothing to undo')
        operation, *args, state = self._history.pop()
        if operation == 'add_vault':
            self._vaults.pop(args[0])
        elif operation == 'deposit':
            vault, denomination, count, _ = args
            self._vaults[vault][denomination] -= count
            if self._vaults[vault][denomination] == 0:
                del self._vaults[vault][denomination]
        elif operation == 'withdraw':
            vault, denomination, count, _ = args
            self._vaults[vault].setdefault(denomination, 0)
            self._vaults[vault][denomination] += count
        elif operation == 'consolidate':
            from_vault, to_vault, moved, _ = args
            for denomination in self._vaults[to_vault]:
                self._vaults[from_vault].setdefault(denomination, 0)
                self._vaults[from_vault][denomination] += self._vaults[to_vault][denomination]
                self._vaults[to_vault][denomination] = 0
            self._vaults = copy.deepcopy(state)
        elif operation == 'close_vault':
            name, into, moved, _ = args
            for denomination in self._vaults[into]:
                self._vaults[name].setdefault(denomination, 0)
                self._vaults[name][denomination] += self._vaults[into][denomination]
                self._vaults[into][denomination] = 0
            self._vaults[name] = copy.deepcopy(state[name])
            del self._vaults[into]
        else:
            raise VaultError(f'Unknown operation: {operation}')

    def get_count(self, vault, denomination):
        self._check_vault(vault)
        self._check_denomination(denomination)
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault):
        self._check_vault(vault)
        return sorted(self._vaults[vault])

    def get_vaults(self):
        return list(self._vaults)

    def _check_vault(self, vault):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')

    def _check_denomination(self, denomination):
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')

    def _check_count(self, count):
        if count < 1:
            raise ValueError(f'Count {count} must be greater than 0')
