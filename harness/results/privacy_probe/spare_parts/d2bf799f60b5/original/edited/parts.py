class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self.bins = {}
        self._history = []
        self._index = -1

    def _record_state(self):
        # Record the current state of bins and history
        if self._index != len(self._history) - 1:
            self._history = self._history[:self._index + 1]
        self._history.append((self.bins.copy(), self._history.copy()))
        self._index += 1

    def _restore_state(self, state):
        self.bins, self._history = state
        self._index -= 1

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._record_state()
        self.bins[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_state()
        if part not in self.bins[bin_name]:
            self.bins[bin_name][part] = 0
        self.bins[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if part not in self.bins[bin_name] or self.bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        self._record_state()
        self.bins[bin_name][part] -= count
        if self.bins[bin_name][part] == 0:
            del self.bins[bin_name][part]

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self.bins or into not in self.bins:
            raise KeyError(f"Bin '{source}' or '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        self._record_state()
        moved_parts = 0
        for part, count in self.bins[source].items():
            self.bins[into][part] = self.bins[into].get(part, 0) + count
            moved_parts += count
        del self.bins[source]
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        self._record_state()
        parts_count = sum(self.bins[name].values())
        del self.bins[name]
        return parts_count

    def undo(self) -> None:
        if self._index == -1:
            raise StoreError("Nothing to undo")
        # Restore the previous state
        self._restore_state(self._history[self._index])

    def get_count(self, bin_name: str, part: str) -> int:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self.bins[bin_name].get(part, 0)

    def get_parts(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return sorted(self.bins[bin_name].keys())

    def get_bins(self) -> list[str]:
        return list(self.bins.keys())
