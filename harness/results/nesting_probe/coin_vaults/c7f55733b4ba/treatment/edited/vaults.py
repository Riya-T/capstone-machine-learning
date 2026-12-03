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

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault {name!r} already exists")
        self._vaults[name] = {}
        self._history.append(('add_vault', name, {}))

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        self._deposit(vault, denomination, count)
        self._history.append(('deposit', vault, denomination, count))

    def _deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        self._withdraw(vault, denomination, count)
        self._history.append(('withdraw', vault, denomination, count))

    def _withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(vault)
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in {vault}")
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
        from_vault_copy = copy.deepcopy(self._vaults[from_vault])
        for denomination, count in from_vault_copy.items():
            self._withdraw(from_vault, denomination, count)
            self._deposit(to_vault, denomination, count)
            total_count += count
        self._history.append(('consolidate', from_vault, to_vault, from_vault_copy))
        return total_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(name)
        if into not in self._vaults:
            raise KeyError(into)
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        total_count = 0
        vault_copy = copy.deepcopy(self._vaults[name])
        for denomination, count in vault_copy.items():
            self._withdraw(name, denomination, count)
            self._deposit(into, denomination, count)
            total_count += count
        del self._vaults[name]
        self._history.append(('close_vault', name, into, vault_copy))
        return total_count

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        operation, *args = self._history.pop()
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
            from_vault, to_vault, from_vault_copy = args
            for denomination, count in from_vault_copy.items():
                self._withdraw(to_vault, denomination, count)
                self._deposit(from_vault, denomination, count)
        elif operation == 'close_vault':
            name, into, vault_copy = args
            for denomination, count in vault_copy.items():
                self._withdraw(into, denomination, count)
                self._deposit(name, denomination, count)
            self._vaults[name] = vault_copy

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
