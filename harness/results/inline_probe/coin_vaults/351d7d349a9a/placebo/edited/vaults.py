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
        self._record_state()
        self._vaults[name] = {}

    def deposit(self, vault, denomination, count):
        self._deposit(vault, denomination, count)

    def _deposit(self, vault, denomination, count):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')
        if count <= 0:
            raise ValueError('Count must be greater than 0')
        self._record_state()
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault, denomination, count):
        self._withdraw(vault, denomination, count)

    def _withdraw(self, vault, denomination, count):
        if vault not in self._vaults:
            raise KeyError(f'Vault {vault!r} does not exist')
        if denomination not in self._denominations:
            raise ValueError(f'Denomination {denomination} is not accepted')
        if count <= 0:
            raise ValueError('Count must be greater than 0')
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f'Not enough coins of denomination {denomination} in vault {vault!r}')
        self._record_state()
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
        self._record_state()
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            self.withdraw(from_vault, denomination, count)
            self.deposit(to_vault, denomination, count)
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
        self._record_state()
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            self.withdraw(name, denomination, count)
            self.deposit(into, denomination, count)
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

    def undo(self):
        if not self._history:
            raise VaultError("Nothing left to undo")
        state = self._history.pop()
        self._vaults = copy.deepcopy(state['vaults'])

    def _record_state(self):
        if not hasattr(self, '_record_state_in_progress') or not self._record_state_in_progress:
            self._history.append({
                'vaults': copy.deepcopy(self._vaults)
            })

    def _start_recording(self):
        self._record_state_in_progress = True

    def _stop_recording(self):
        self._record_state_in_progress = False

    def _call_with_recording(self, func, *args, **kwargs):
        self._start_recording()
        try:
            return func(*args, **kwargs)
        finally:
            self._stop_recording()
