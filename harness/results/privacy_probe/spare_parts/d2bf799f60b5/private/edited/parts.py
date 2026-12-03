class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._history = []
        self._skipped_history = []

    def _record_state(self):
        self._history.append(self._bins.copy())
        self._skipped_history.append([])

    def undo(self) -> None:
        if not self._history:
            raise StoreError("Nothing to undo")
        previous_state = self._history.pop()
        skipped_operations = self._skipped_history.pop()
        self._bins = previous_state
        for operation in skipped_operations:
            operation()

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._record_state()
        self._skipped_history[-1].append(lambda: self._bins.pop(name))
        self._bins[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_state()
        if part not in self._bins[bin_name]:
            self._skipped_history[-1].append(lambda: self._bins[bin_name].pop(part))
        initial_count = self._bins[bin_name].get(part, 0)
        self._skipped_history[-1].append(lambda: self._bins[bin_name][part] = initial_count)
        self._bins[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if part not in self._bins[bin_name] or self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        self._record_state()
        initial_count = self._bins[bin_name][part]
        self._skipped_history[-1].append(lambda: self._bins[bin_name][part] = initial_count)
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            self._skipped_history[-1].append(lambda: self._bins[bin_name].pop(part))

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"Bin '{source}' or '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        self._record_state()
        moved_parts = 0
        source_bin = self._bins[source].copy()
        for part, count in self._bins[source].items():
            self._bins[into][part] = self._bins[into].get(part, 0) + count
            moved_parts += count
        self._skipped_history[-1].append(lambda: self._bins[source] = source_bin)
        del self._bins[source]
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        self._record_state()
        parts_count = sum(self._bins[name].values())
        self._skipped_history[-1].append(lambda: self._bins[name] = self._bins.pop(name))
        del self._bins[name]
        return parts_count

    def get_count(self, bin_name: str, part: str) -> int:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self._bins[bin_name].get(part, 0)

    def get_parts(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return sorted(self._bins[bin_name].keys())

    def get_bins(self) -> list[str]:
        return list(self._bins.keys())
