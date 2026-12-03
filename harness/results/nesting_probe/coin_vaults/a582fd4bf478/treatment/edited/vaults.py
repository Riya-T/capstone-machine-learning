import copy


class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._next_vault = 0
        self._operation_history = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        original_state = copy.deepcopy(self._vaults)
        self._vaults[name] = {}
        self._operation_history.append(('add_vault', original_state, name))

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._deposit(vault, denomination, count)
        original_state = copy.deepcopy(self._vaults)
        self._operation_history.append(('deposit', original_state, vault, denomination, count))

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        if denomination not in (1, 2, 5, 10, 20, 50, 100, 200):
            raise ValueError(f"Invalid denomination {denomination!r}")
        if count <= 0:
            raise ValueError(f"Invalid count {count!r}")
        if vault not in self._vaults:
            raise KeyError(f"Vault {vault!r} not found")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._withdraw(vault, denomination, count)
        original_state = copy.deepcopy(self._vaults)
        self._operation_history.append(('withdraw', original_state, vault, denomination, count))

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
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
        original_state = copy.deepcopy(self._vaults)
        for denomination, count in copy.copy(self._vaults[from_vault]).items():
            self._withdraw(from_vault, denomination, count)
            self._deposit(to_vault, denomination, count)
            total += count
        self._operation_history.append(('consolidate', original_state, from_vault, to_vault))
        return total

    def close_vault(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot close vault {name!r} into itself")
        if name not in self._vaults:
            raise KeyError(f"Vault {name!r} not found")
        if into not in self._vaults:
            raise KeyError(f"Vault {into!r} not found")
        total = 0
        original_state = copy.deepcopy(self._vaults)
        for denomination, count in copy.copy(self._vaults[name]).items():
            self._withdraw(name, denomination, count)
            self._deposit(into, denomination, count)
            total += count
        del self._vaults[name]
        self._operation_history.append(('close_vault', original_state, name, into))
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

    def undo(self) -> None:
        if not self._operation_history:
            raise VaultError("Nothing to undo")
        operation, original_state, *args = self._operation_history.pop()
        self._vaults = copy.deepcopy(original_state)
        if operation == 'add_vault':
            name = args[0]
            del self._vaults[name]
        elif operation == 'deposit':
            vault, denomination, count = args
            self._withdraw(vault, denomination, count)
        elif operation == 'withdraw':
            vault, denomination, count = args
            self._deposit(vault, denomination, count)
        elif operation == 'consolidate':
            from_vault, to_vault = args
            for denomination in self._vaults[from_vault]:
                count = self._vaults[from_vault][denomination]
                self._deposit(from_vault, denomination, count)
                self._withdraw(to_vault, denomination, count)
        elif operation == 'close_vault':
            name, into = args
            self._vaults[name] = {}
            for denomination in self._vaults[into]:
                count = self._vaults[into][denomination]
                self._deposit(name, denomination, count)
                self._withdraw(into, denomination, count)
