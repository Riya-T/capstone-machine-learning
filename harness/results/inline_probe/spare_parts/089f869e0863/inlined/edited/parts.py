import copy


class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._bin_order = []
        self._history = []

    def _record_state(self):
        self._history.append((copy.deepcopy(self._bins), copy.deepcopy(self._bin_order)))

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._record_state()
        self._bins[name] = {}
        self._bin_order.append(name)

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._record_state()
        self._bins[bin_name][part] = self._bins[bin_name].get(part, 0) + count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count < 0:
            return
        if part not in self._bins[bin_name] or self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part}s in bin '{bin_name}'")
        self._record_state()
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"Bin '{source}' or '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        self._record_state()
        moved_parts = 0
        for part, count in copy.deepcopy(self._bins[source]).items():
            if into not in self._bins:
                raise KeyError(f"Bin '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            self._bins[into][part] = self._bins[into].get(part, 0) + count
            moved_parts += count
        del self._bins[source]
        self._bin_order.remove(source)
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        self._record_state()
        parts = sum(self._bins[name].values())
        del self._bins[name]
        self._bin_order.remove(name)
        return parts

    def get_count(self, bin_name: str, part: str) -> int:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self._bins[bin_name].get(part, 0)

    def get_parts(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return sorted(self._bins[bin_name].keys())

    def get_bins(self) -> list[str]:
        return self._bin_order

    def undo(self) -> None:
        if not self._history:
            raise StoreError("Nothing to undo")
        self._bins, self._bin_order = self._history.pop()
