class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self.bins = {}
        self.history = []

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise StoreError(f"Bin '{name}' already exists")
        self.history.append(('add_bin', name, None, self.bins.copy()))
        self.bins[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if part not in self.bins[bin_name]:
            self.bins[bin_name][part] = 0
        self.history.append(('stock', bin_name, part, self.bins[bin_name].get(part), self.bins.copy()))
        self.bins[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if part not in self.bins[bin_name]:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        if count <= 0:
            return
        if self.bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts '{part}' in bin '{bin_name}'")
        self.history.append(('take', bin_name, part, self.bins[bin_name][part], self.bins.copy()))
        self.bins[bin_name][part] -= count
        if self.bins[bin_name][part] == 0:
            del self.bins[bin_name][part]

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self.bins:
            raise KeyError(f"Bin '{source}' does not exist")
        if into not in self.bins:
            raise KeyError(f"Bin '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        moved_parts = 0
        source_parts = self.bins[source].copy()
        for part, count in self.bins[source].items():
            self.bins[into][part] = self.bins[into].get(part, 0) + count
            moved_parts += count
        self.history.append(('merge_bins', source, into, source_parts, self.bins.copy()))
        del self.bins[source]
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        parts_count = sum(self.bins[name].values())
        self.history.append(('scrap_bin', name, None, self.bins[name].copy(), self.bins.copy()))
        del self.bins[name]
        return parts_count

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

    def undo(self) -> None:
        if not self.history:
            raise StoreError("Nothing to undo")
        operation, *args = self.history.pop()
        if operation == 'add_bin':
            name = args[0]
            del self.bins[name]
        elif operation == 'stock':
            bin_name, part, old_count, old_bins = args
            if old_count is None:
                del self.bins[bin_name][part]
            else:
                self.bins[bin_name][part] = old_count
            self.bins = old_bins
        elif operation == 'take':
            bin_name, part, old_count, old_bins = args
            if old_count is None:
                self.bins[bin_name][part] = 0
                if part in self.bins[bin_name]:
                    del self.bins[bin_name][part]
            else:
                self.bins[bin_name][part] = old_count
            self.bins = old_bins
        elif operation == 'merge_bins':
            source, into, source_parts, old_bins = args
            self.bins[source] = source_parts
            for part, count in source_parts.items():
                self.bins[into][part] -= count
                if self.bins[into][part] == 0:
                    del self.bins[into][part]
            self.bins = old_bins
        elif operation == 'scrap_bin':
            name, parts, old_bins = args
            self.bins[name] = parts
            self.bins = old_bins
