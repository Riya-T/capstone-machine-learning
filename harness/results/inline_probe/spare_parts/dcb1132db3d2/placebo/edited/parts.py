import copy

class StoreError(Exception):
    pass

class NotEnoughParts(StoreError):
    pass

class PartsStore:
    def __init__(self):
        self._bins = []
        self._bin_parts = {}
        self._history = []

    def _record_state(self):
        # Record the current state of the store
        state = {
            '_bins': copy.deepcopy(self._bins),
            '_bin_parts': copy.deepcopy(self._bin_parts)
        }
        self._history.append(state)

    def _apply_state(self, state):
        # Apply a recorded state to the store
        self._bins = state['_bins']
        self._bin_parts = state['_bin_parts']

    def undo(self) -> None:
        if not self._history:
            raise StoreError("Nothing to undo.")
        # Pop the last recorded state
        last_state = self._history.pop()
        self._apply_state(last_state)

    def add_bin(self, name: str) -> None:
        self._record_state()
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists.")
        self._bins.append(name)
        self._bin_parts[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        self._record_state()
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if part not in self._bin_parts[bin_name]:
            self._bin_parts[bin_name][part] = 0
        self._bin_parts[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        self._record_state()
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        if part not in self._bin_parts[bin_name] or self._bin_parts[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts of '{part}' in bin '{bin_name}'.")
        self._bin_parts[bin_name][part] -= count

    def merge_bins(self, source: str, into: str) -> int:
        self._record_state()
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"One or both of bins '{source}' and '{into}' do not exist.")
        if source == into:
            raise ValueError("Cannot merge a bin into itself.")
        parts_to_move = copy.deepcopy(self._bin_parts[source])
        for part, count in parts_to_move.items():
            if part not in self._bin_parts[into]:
                self._bin_parts[into][part] = 0
            self._bin_parts[into][part] += count
        self.scrap_bin(source)
        return sum(parts_to_move.values())

    def scrap_bin(self, name: str) -> int:
        self._record_state()
        return self._scrap_bin(name)

    def _scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist.")
        parts_to_scrap = sum(self._bin_parts[name].values())
        self._bin_parts.pop(name)
        self._bins.remove(name)
        return parts_to_scrap

    def get_count(self, bin_name: str, part: str) -> int:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        return self._bin_parts[bin_name].get(part, 0)

    def get_parts(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        return sorted(part for part in self._bin_parts[bin_name] if self._bin_parts[bin_name][part] > 0)

    def get_bins(self) -> list[str]:
        return self._bins.copy()
