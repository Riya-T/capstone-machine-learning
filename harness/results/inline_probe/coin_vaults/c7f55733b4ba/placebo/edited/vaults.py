import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    _denominations = {1, 2, 5, 10, 20, 50, 100, 200}

    def __init__(self):
        self._vaults = {}
        self._history = []
        self._actions = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._record_state('add_vault', (name,))
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._deposit(vault, denomination, count)

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_state('deposit', (vault, denomination, count))
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._withdraw(vault, denomination, count)

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in {vault}")
        self._record_state('withdraw', (vault, denomination, count))
        self._vaults[vault][denomination] -= count
        if not self._vaults[vault][denomination]:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(from_vault)
        if to_vault not in self._vaults:
            raise KeyError(to_vault)
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate a vault into itself")
        total_count = 0
        self._record_state('consolidate', (from_vault, to_vault))
        for denomination, count in copy.copy(self._vaults[from_vault]).items():
            self.withdraw(from_vault, denomination, count)
            self.deposit(to_vault, denomination, count)
            total_count += count
        return total_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(name)
        if into not in self._vaults:
            raise KeyError(into)
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        total_count = 0
        self._record_state('close_vault', (name, into))
        for denomination, count in copy.copy(self._vaults[name]).items():
            self.withdraw(name, denomination, count)
            self.deposit(into, denomination, count)
            total_count += count
        del self._vaults[name]
        return total_count

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(vault)
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(vault)
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())

    def undo(self) -> None:
        if not self._actions:
            raise VaultError("Nothing to undo")
        action, args = self._actions.pop()
        self._vaults = copy.deepcopy(self._history.pop())
        if action == 'add_vault':
            del self._vaults[args[0]]
        elif action == 'deposit':
            self.withdraw(*args)
        elif action == 'withdraw':
            self.deposit(*args)
        elif action == 'consolidate':
            from_vault, to_vault = args
            self.consolidate(to_vault, from_vault)
        elif action == 'close_vault':
            name, into = args
            self.close_vault(into, name)

    def _record_state(self, action: str, args: tuple) -> None:
        self._history.append(copy.deepcopy(self._vaults))
        self._actions.append((action, args))
