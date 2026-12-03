class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self.vaults = {}
        self.denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self.history = []

    def _record_change(self, action, *args, **kwargs):
        self.history.append((action, args, kwargs, self.vaults.copy()))

    def add_vault(self, name: str) -> None:
        if name in self.vaults:
            raise VaultError(f"Vault '{name}' already exists")
        self._record_change("add_vault", name)
        self.vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self.vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self.denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_change("deposit", vault, denomination, count)
        self.vaults[vault][denomination] = self.vaults[vault].get(denomination, 0) + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self.vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self.denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self.vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault '{vault}'")
        self._record_change("withdraw", vault, denomination, count)
        self.vaults[vault][denomination] -= count
        if self.vaults[vault][denomination] == 0:
            del self.vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self.vaults:
            raise KeyError(f"Vault '{from_vault}' does not exist")
        if to_vault not in self.vaults:
            raise KeyError(f"Vault '{to_vault}' does not exist")
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate into the same vault")
        moved_count = 0
        changes = {}
        for denomination, count in list(self.vaults[from_vault].items()):
            moved_count += count
            self.vaults[to_vault][denomination] = self.vaults[to_vault].get(denomination, 0) + count
            del self.vaults[from_vault][denomination]
            changes[denomination] = count
        self._record_change("consolidate", from_vault, to_vault, moved_count, changes)
        return moved_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self.vaults:
            raise KeyError(f"Vault '{name}' does not exist")
        if into not in self.vaults:
            raise KeyError(f"Vault '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot close into the same vault")
        moved_count = 0
        changes = {}
        for denomination, count in list(self.vaults[name].items()):
            moved_count += count
            self.vaults[into][denomination] = self.vaults[into].get(denomination, 0) + count
            del self.vaults[name][denomination]
            changes[denomination] = count
        self._record_change("close_vault", name, into, moved_count, changes)
        del self.vaults[name]
        return moved_count

    def undo(self) -> None:
        if not self.history:
            raise VaultError("Nothing to undo")
        action, args, kwargs, previous_state = self.history.pop()
        if action == "add_vault":
            del self.vaults[args[0]]
        elif action == "deposit":
            vault, denomination, count = args
            self.vaults[vault][denomination] -= count
            if self.vaults[vault][denomination] == 0:
                del self.vaults[vault][denomination]
        elif action == "withdraw":
            vault, denomination, count = args
            self.vaults[vault][denomination] = self.vaults[vault].get(denomination, 0) + count
        elif action == "consolidate":
            from_vault, to_vault, moved_count, changes = args
            for denomination, count in changes.items():
                self.vaults[from_vault][denomination] = count
                self.vaults[to_vault][denomination] -= count
                if self.vaults[to_vault][denomination] == 0:
                    del self.vaults[to_vault][denomination]
        elif action == "close_vault":
            name, into, moved_count, changes = args
            for denomination, count in changes.items():
                self.vaults[name][denomination] = count
                self.vaults[into][denomination] -= count
                if self.vaults[into][denomination] == 0:
                    del self.vaults[into][denomination]
            self.vaults[name] = previous_state[name]

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self.vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self.denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        return self.vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self.vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        return sorted(self.vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self.vaults.keys())
