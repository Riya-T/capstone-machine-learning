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
        self._undo_stack = []

    def add_vault(self, name):
        if name in self._vaults:
            raise VaultError(f'Vault {name!r} already exists')
        self._record_state()
        self._vaults[name] = {}
        self._undo_stack.append(('add_vault', (name,)))

    def deposit(self, vault, denomination, count):
        self._deposit(vault, denomination, count)
        self._undo_stack.append(('deposit', (vault, denomination, count)))

    def _deposit(self, vault, denomination, count):
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        self._record_state()
        self._vaults[vault].setdefault(denomination, 0)
        self._vaults[vault][denomination] += count

    def withdraw(self, vault, denomination, count):
        self._withdraw(vault, denomination, count)
        self._undo_stack.append(('withdraw', (vault, denomination, count)))

    def _withdraw(self, vault, denomination, count):
        self._check_vault(vault)
        self._check_denomination(denomination)
        self._check_count(count)
        self._record_state()
        if denomination not in self._vaults[vault] or self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f'Not enough {denomination} coins in vault {vault!r}')
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault, to_vault):
        self._check_vault(from_vault)
        self._check_vault(to_vault)
        if from_vault == to_vault:
            raise ValueError('Cannot consolidate a vault into itself')
        self._record_state()
        moved = 0
        for denomination, count in list(self._vaults[from_vault].items()):
            self.withdraw(from_vault, denomination, count)
            self.deposit(to_vault, denomination, count)
            moved += count
        self._undo_stack.append(('consolidate', (from_vault, to_vault, moved)))
        return moved

    def close_vault(self, name, into):
        self._check_vault(name)
        self._check_vault(into)
        if name == into:
            raise ValueError('Cannot close a vault into itself')
        self._record_state()
        moved = 0
        for denomination, count in list(self._vaults[name].items()):
            self.withdraw(name, denomination, count)
            self.deposit(into, denomination, count)
            moved += count
        del self._vaults[name]
        self._undo_stack.append(('close_vault', (name, into, moved)))
        return moved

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

    def _record_state(self):
        self._history.append(copy.deepcopy(self._vaults))

    def undo(self):
        if not self._undo_stack:
            raise VaultError("Nothing to undo")
        action, args = self._undo_stack.pop()
        if action == 'add_vault':
            name = args[0]
            del self._vaults[name]
        elif action == 'deposit':
            vault, denomination, count = args
            self.withdraw(vault, denomination, count)
        elif action == 'withdraw':
            vault, denomination, count = args
            self.deposit(vault, denomination, count)
        elif action == 'consolidate':
            from_vault, to_vault, moved = args
            for denomination, count in list(self._vaults[to_vault].items()):
                self.withdraw(to_vault, denomination, count)
                self.deposit(from_vault, denomination, count)
        elif action == 'close_vault':
            name, into, moved = args
            for denomination, count in list(self._vaults[into].items()):
                self.withdraw(into, denomination, count)
                self.deposit(name, denomination, count)
            self._vaults[name] = {}
        self._vaults = self._history.pop()
