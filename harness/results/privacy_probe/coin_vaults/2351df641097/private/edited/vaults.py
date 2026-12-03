class VaultError(Exception):
    pass


class NotEnoughCoins(VaultError):
    pass


class Vaults:
    def __init__(self):
        self._vaults = {}
        self._denominations = {1, 2, 5, 10, 20, 50, 100, 200}
        self._history = []

    def _record_state(self):
        return {
            'vaults': {name: vault.copy() for name, vault in self._vaults.items()},
        }

    def _undo_operation(self, state):
        self._vaults = {name: vault.copy() for name, vault in state['vaults'].items()}

    def add_vault(self, name: str) -> None:
        if name in self._vaults:
            raise VaultError(f"Vault '{name}' already exists")
        state = self._record_state()
        try:
            self._vaults[name] = {}
            self._history.append(('add_vault', state))
        except Exception as e:
            self._undo_operation(state)
            raise e

    def deposit(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        state = self._record_state()
        try:
            self._vaults[vault][denomination] = self._vaults[vault].get(denomination, 0) + count
            self._history.append(('deposit', state))
        except Exception as e:
            self._undo_operation(state)
            raise e

    def withdraw(self, vault: str, denomination: int, count: int) -> None:
        if vault not in self._vaults:
            raise KeyError(f"Vault '{vault}' does not exist")
        if denomination not in self._denominations:
            raise ValueError(f"Denomination {denomination} is not accepted")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if self._vaults[vault].get(denomination, 0) < count:
            raise NotEnoughCoins(f"Not enough {denomination} coins in vault '{vault}'")
        state = self._record_state()
        try:
            self._vaults[vault][denomination] -= count
            if self._vaults[vault][denomination] == 0:
                del self._vaults[vault][denomination]
            self._history.append(('withdraw', state))
        except Exception as e:
            self._undo_operation(state)
            raise e

    def consolidate(self, from_vault: str, to_vault: str) -> int:
        if from_vault not in self._vaults:
            raise KeyError(f"Vault '{from_vault}' does not exist")
        if to_vault not in self._vaults:
            raise KeyError(f"Vault '{to_vault}' does not exist")
        if from_vault == to_vault:
            raise ValueError("Cannot consolidate a vault into itself")
        state = self._record_state()
        try:
            moved_coins = 0
            for denomination, count in list(self._vaults[from_vault].items()):
                moved_coins += count
                self._vaults[to_vault][denomination] = self._vaults[to_vault].get(denomination, 0) + count
                del self._vaults[from_vault][denomination]
            self._history.append(('consolidate', state))
            return moved_coins
        except Exception as e:
            self._undo_operation(state)
            raise e

    def close_vault(self, name: str, into: str) -> int:
        if name not in self._vaults:
            raise KeyError(f"Vault '{name}' does not exist")
        if into not in self._vaults:
            raise KeyError(f"Vault '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot close a vault into itself")
        state = self._record_state()
        try:
            moved_coins = 0
            for denomination, count in list(self._vaults[name].items()):
                moved_coins += count
                self._vaults[into][denomination] = self._vaults[into].get(denomination, 0) + count
            closed_vault = self._vaults[name]
            del self._vaults[name]
            self._history.append(('close_vault', state))
            return moved_coins
        except Exception as e:
            self._undo_operation(state)
            raise e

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
        operation, state = self._history.pop()
        self._undo_operation(state)
