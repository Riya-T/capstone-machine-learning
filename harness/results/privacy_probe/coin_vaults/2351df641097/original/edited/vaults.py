class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self.vaults = {}
        self.denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self.history = []

    def add_vault(self, name: str) -> None:
        if name in self.vaults:
            raise VaultError(f"Vault '{name}' already exists")
        self._record_state()
        self.vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self.vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self.denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_state()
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
        self._record_state()
        self.vaults[vault][denomination] -= count
        if self.vaults[vault][denomination] == 0:
            del self.vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self.vaults:
            raise KeyError(f"Vault '{from_vault}' does not exist")
        if to_vault not in self.vaults:
            raise KeyError(f"Vault '{to_vault}' does not exist")
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate a vault into itself")
        self._record_state()
        moved_coins = 0
        for denomination, count in list(self.vaults[from_vault].items()):
            moved_coins += count
            self.vaults[to_vault][denomination] = self.vaults[to_vault].get(denomination, 0) + count
            del self.vaults[from_vault][denomination]
        return moved_coins

    def close_vault(self, name: str, into: str) -> int:
        if name not in self.vaults:
            raise KeyError(f"Vault '{name}' does not exist")
        if into not in self.vaults:
            raise KeyError(f"Vault '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        self._record_state()
        moved_coins = 0
        for denomination, count in list(self.vaults[name].items()):
            moved_coins += count
            self.vaults[into][denomination] = self.vaults[into].get(denomination, 0) + count
        closed_vault = self.vaults[name]
        del self.vaults[name]
        return moved_coins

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

    def undo(self) -> None:
        if not self.history:
            raise VaultError("Nothing to undo")
        last_state, last_operation = self.history.pop()
        self.vaults = last_state

    def _record_state(self):
        self.history.append((self.vaults.copy(), None))
