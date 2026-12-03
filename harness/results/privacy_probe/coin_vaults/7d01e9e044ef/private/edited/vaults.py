class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self._history = []

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault '{name}' already exists")
        self._history.append(('add_vault', name, None))
        self._vaults[name] = {}

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        original_count = self._vaults[vault].get(denomination, 0)
        self._history.append(('deposit', vault, denomination, original_count))
        self._vaults[vault][denomination] = original_count + count

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault '{vault}'")
        original_count = self._vaults[vault][denomination]
        self._history.append(('withdraw', vault, denomination, original_count))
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
        original_to_vault = {denomination: self._vaults[to_vault].get(denomination, 0) for denomination in self._vaults[to_vault]}
        original_from_vault = {denomination: self._vaults[from_vault].get(denomination, 0) for denomination in self._vaults[from_vault]}
        self._history.append(('consolidate', from_vault, to_vault, original_from_vault, original_to_vault))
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
        original_into_vault = {denomination: self._vaults[into].get(denomination, 0) for denomination in self._vaults[into]}
        original_name_vault = {denomination: self._vaults[name].get(denomination, 0) for denomination in self._vaults[name]}
        self._history.append(('close_vault', name, into, original_name_vault, original_into_vault))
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

    def undo(self) -> None:
        if not self._history:
            raise VaultError("Nothing to undo")
        action, *args = self._history.pop()
        if action == 'add_vault':
            name = args[0]
            del self._vaults[name]
        elif action == 'deposit':
            vault, denomination, original_count = args
            self._vaults[vault][denomination] = original_count
            if self._vaults[vault][denomination] == 0:
                del self._vaults[vault][denomination]
        elif action == 'withdraw':
            vault, denomination, original_count = args
            self._vaults[vault][denomination] = original_count
        elif action == 'consolidate':
            from_vault, to_vault, original_from_vault, original_to_vault = args
            for denomination, count in list(self._vaults[to_vault].items()):
                if original_to_vault.get(denomination, 0) < count:
                    self._vaults[from_vault][denomination] = (self._vaults[from_vault].get(denomination, 0) +
                                                             count - original_to_vault.get(denomination, 0))
                    self._vaults[to_vault][denomination] = original_to_vault.get(denomination, 0)
                elif original_to_vault.get(denomination, 0) > count:
                    self._vaults[from_vault][denomination] = (self._vaults[from_vault].get(denomination, 0) -
                                                             original_to_vault.get(denomination, 0) + count)
                    self._vaults[to_vault][denomination] = original_to_vault.get(denomination, 0)
                else:
                    del self._vaults[from_vault][denomination]
                    self._vaults[to_vault][denomination] = original_to_vault.get(denomination, 0)
        elif action == 'close_vault':
            name, into, original_name_vault, original_into_vault = args
            for denomination, count in list(self._vaults[into].items()):
                if original_into_vault.get(denomination, 0) < count:
                    self._vaults[name][denomination] = (self._vaults[name].get(denomination, 0) +
                                                       count - original_into_vault.get(denomination, 0))
                    self._vaults[into][denomination] = original_into_vault.get(denomination, 0)
                elif original_into_vault.get(denomination, 0) > count:
                    self._vaults[name][denomination] = (self._vaults[name].get(denomination, 0) -
                                                       original_into_vault.get(denomination, 0) + count)
                    self._vaults[into][denomination] = original_into_vault.get(denomination, 0)
                else:
                    del self._vaults[name][denomination]
                    self._vaults[into][denomination] = original_into_vault.get(denomination, 0)
            self._vaults[name] = original_name_vault
