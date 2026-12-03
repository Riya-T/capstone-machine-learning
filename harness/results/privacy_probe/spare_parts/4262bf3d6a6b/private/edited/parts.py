class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._bin_order = []
        self._history = []

    def _record_operation(self, operation, *args, **kwargs):
        self._history.append((operation, args, kwargs))

    def add_bin(self, name):
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._bins[name] = {}
        self._bin_order.append(name)
        self._record_operation("add_bin", name)

    def stock(self, bin_name, part, count):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        current_count = self._bins[bin_name].get(part, 0)
        self._bins[bin_name][part] = current_count + count
        self._record_operation("stock", bin_name, part, current_count)

    def take(self, bin_name, part, count):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            return
        if part not in self._bins[bin_name] or self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part} in bin '{bin_name}'")
        current_count = self._bins[bin_name][part]
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]
        self._record_operation("take", bin_name, part, current_count)

    def merge_bins(self, source, into):
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"One or both bins '{source}' and '{into}' do not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        source_parts = self._bins[source].copy()
        for part, count in source_parts.items():
            if part in self._bins[into]:
                self._bins[into][part] += count
            else:
                self._bins[into][part] = count
        del self._bins[source]
        self._bin_order.remove(source)
        self._record_operation("merge_bins", source, into, source_parts)

    def scrap_bin(self, name):
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        total_parts = self._bins[name].copy()
        del self._bins[name]
        self._bin_order.remove(name)
        self._record_operation("scrap_bin", name, total_parts)

    def get_count(self, bin_name, part):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self._bins[bin_name].get(part, 0)

    def get_parts(self, bin_name):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return sorted(self._bins[bin_name].keys())

    def get_bins(self):
        return self._bin_order

    def undo(self):
        if not self._history:
            raise StoreError("Nothing to undo")
        operation, args, kwargs = self._history.pop()
        if operation == "add_bin":
            self.remove_bin(args[0])
        elif operation == "stock":
            bin_name, part, current_count = args
            if current_count == 0:
                del self._bins[bin_name][part]
            else:
                self._bins[bin_name][part] = current_count
        elif operation == "take":
            bin_name, part, current_count = args
            self.stock(bin_name, part, current_count)
        elif operation == "merge_bins":
            source, into, source_parts = args
            self._bins[source] = source_parts
            for part, count in source_parts.items():
                self._bins[into][part] -= count
                if self._bins[into][part] == 0:
                    del self._bins[into][part]
            self._bin_order.insert(self._bin_order.index(into) + 1, source)
        elif operation == "scrap_bin":
            name, total_parts = args
            self._bins[name] = total_parts
            self._bin_order.append(name)

    def remove_bin(self, name):
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        del self._bins[name]
        self._bin_order.remove(name)
