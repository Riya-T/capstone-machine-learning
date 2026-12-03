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
        self._history.append(('add_vault', name, copy.deepcopy(self._vaults)))
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._deposit(vault, denomination, count)
        self._history.append(('deposit', vault, denomination, count, copy.deepcopy(self._vaults)))

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Denomination {denomination!r} is not accepted")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._withdraw(vault, denomination, count)
        self._history.append(('withdraw', vault, denomination, count, copy.deepcopy(self._vaults)))

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} does not exist")
        if denomination not in self._vaults[vault]:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
        if count <= 0:
            raise ValueError(f"Count {count!r} must be greater than 0")
        if self._vaults[vault][denomination] < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault {vault!r}")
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
        for denomination, count in copy.deepcopy(self._vaults[from_vault]).items():
            self.withdraw(from_vault, denomination, count)
            self.deposit(to_vault, denomination, count)
            moved += count
        self._history.append(('consolidate', from_vault, to_vault, moved, copy.deepcopy(self._vaults)))
        return moved

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close {name!r} into itself")
        moved = 0
        for denomination, count in copy.deepcopy(self._vaults[name]).items():
            self.withdraw(name, denomination, count)
            self.deposit(into, denomination, count)
            moved += count
        del self._vaults[name]
        self._history.append(('close_vault', name, into, moved, copy.deepcopy(self._vaults)))
        return moved

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        action, *args, snapshot = self._history.pop()
        self._vaults = copy.deepcopy(snapshot)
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
            for denomination, count in copy.deepcopy(self._vaults[to_vault]).items():
                if count > 0:
                    self.withdraw(to_vault, denomination, count)
                    self.deposit(from_vault, denomination, count)
        elif action == 'close_vault':
            name, into, moved = args
            for denomination, count in copy.deepcopy(self._vaults[into]).items():
                if count > 0:
                    self.withdraw(into, denomination, count)
                    self.deposit(name, denomination, count)
            self.add_vault(name)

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
