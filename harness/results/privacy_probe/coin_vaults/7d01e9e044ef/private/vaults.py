class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault '{name}' already exists")
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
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
        self._vaults[vault][denomination] -= count
        if self._vaults[vault][denomination] == 0:
            del self._vaults[vault][denomination]

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(f"Vault '{from_vault}' does not exist")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault '{to_vault}' does not exist")
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate into the same vault")
        moved_count = 0
        for denomination, count in list(self._vaults[from_vault].items()):
            moved_count += count
            self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
            del self._vaults[from_vault][denomination]
        return moved_count

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault '{name}' does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot close into the same vault")
        moved_count = 0
        for denomination, count in list(self._vaults[name].items()):
            moved_count += count
            self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
            del self._vaults[name][denomination]
        del self._vaults[name]
        return moved_count

    def get_count(self, vault: str, denomination: int) -> int:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        return self._vaults[vault].get(denomination, 0)

    def get_denominations(self, vault: str) -> list[int]:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        return sorted(self._vaults[vault].keys())

    def get_vaults(self) -> list[str]:
        return list(self._vaults.keys())
