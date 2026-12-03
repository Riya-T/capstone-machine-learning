class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._history = []

    def _record_operation(self, method_name, *args, **kwargs, old_state=None):
        self._history.append((method_name, args, kwargs, old_state))

    def _undo_operation(self):
        if not self._history:
            raise StoreError("Nothing left to undo")
        method_name, args, kwargs, old_state = self._history.pop()
        if old_state is not None:
            self._bins = old_state.copy()
        return method_name, args, kwargs

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        old_state = self._bins.copy()
        self._bins[name] = {}
        self._record_operation("add_bin", name, old_state=old_state)

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        old_state = self._bins.copy()
        if part not in self._bins[bin_name]:
            self._bins[bin_name][part] = 0
        self._bins[bin_name][part] += count
        self._record_operation("stock", bin_name, part, count, old_state=old_state)

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if part not in self._bins[bin_name]:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        if count <= 0:
            return
        old_state = self._bins.copy()
        if self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]
        self._record_operation("take", bin_name, part, count, old_state=old_state)

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins:
            raise KeyError(f"Bin '{source}' does not exist")
        if into not in self._bins:
            raise KeyError(f"Bin '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        old_state = self._bins.copy()
        moved_parts = 0
        for part, count in self._bins[source].items():
            self._bins[into][part] = self._bins[into].get(part, 0) + count
            moved_parts += count
        del self._bins[source]
        self._record_operation("merge_bins", source, into, old_state=old_state)
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        old_state = self._bins.copy()
        parts_count = sum(self._bins[name].values())
        del self._bins[name]
        self._record_operation("scrap_bin", name, old_state=old_state)
        return parts_count

    def undo(self) -> None:
        method_name, args, kwargs = self._undo_operation()
        if method_name == "add_bin":
            name = args[0]
            del self._bins[name]
        elif method_name == "stock":
            bin_name, part, count = args
            self._bins[bin_name][part] -= count
            if self._bins[bin_name][part] == 0:
                del self._bins[bin_name][part]
        elif method_name == "take":
            bin_name, part, count = args
            self._bins[bin_name][part] += count
        elif method_name == "merge_bins":
            source, into = args
            self._bins[source] = {}
            for part, count in self._bins[into].items():
                if part in self._bins[source]:
                    self._bins[source][part] += count
                else:
                    self._bins[source][part] = count
                self._bins[into][part] -= count
                if self._bins[into][part] == 0:
                    del self._bins[into][part]
        elif method_name == "scrap_bin":
            name = args[0]
            self._bins[name] = {}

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
