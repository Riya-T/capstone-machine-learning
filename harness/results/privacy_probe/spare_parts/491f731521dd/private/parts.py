class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._bins[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if part not in self._bins[bin_name]:
            self._bins[bin_name][part] = 0
        self._bins[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if part not in self._bins[bin_name]:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        if count <= 0:
            return
        if self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins:
            raise KeyError(f"Bin '{source}' does not exist")
        if into not in self._bins:
            raise KeyError(f"Bin '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        moved_parts = 0
        for part, count in self._bins[source].items():
            self._bins[into][part] = self._bins[into].get(part, 0) + count
            moved_parts += count
        del self._bins[source]
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        parts_count = sum(self._bins[name].values())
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
