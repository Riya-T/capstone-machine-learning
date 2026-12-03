class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self._history = []

    def _record_operation(self, method_name, args):
        # Record the current state of the vaults before the operation
        state_before = {name: vault.copy() for name, vault in self._vaults.items()}
        self._history.append((method_name, args, state_before))

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault '{name}' already exists")
        self._record_operation("add_vault", (name,))
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_operation("deposit", (vault, denomination, count))
        self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault '{vault}'")
        self._record_operation("withdraw", (vault, denomination, count))
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(f"Vault '{from_vault}' does not exist")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault '{to_vault}' does not exist")
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate a vault into itself")
        moved_count = 0
        for denomination, count in list(self._vaults[from_vault].items()):
            moved_count += count
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            del self._vaults[from_vault][denomination]
        self._record_operation("consolidate", (from_vault, to_vault))
        return moved_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault '{name}' does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        moved_count = 0
        for denomination, count in list(self._vaults[name].items()):
            moved_count += count
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
        del self._vaults[name]
        self._record_operation("close_vault", (name, into))
        return moved_count

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        method_name, args, state_before = self._history.pop()
        if method_name == "consolidate":
            from_vault, to_vault = args
            for denomination, count in self._vaults[to_vault].items():
                self._vaults[from_vault][denomination] = self._vaults[from_vault].get(denomination, 0) + count
                del self._vaults[to_vault][denomination]
        elif method_name == "close_vault":
            name, into = args
            self._vaults[name] = {}
            for denomination, count in self._vaults[into].items():
                if denomination in self._vaults[name]:
                    self._vaults[name][denomination] += count
                else:
                    self._vaults[name][denomination] = count
                del self._vaults[into][denomination]
        else:
            self._vaults = {name: vault.copy() for name, vault in state_before.items()}

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())
