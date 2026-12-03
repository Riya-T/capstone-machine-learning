class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self.bins = {}
        self.bin_order = []
        self.history = []

    def add_bin(self, name):
        if name in self.bins:
            raise StoreError(f"Bin '{name}' already exists")
        self.bins[name] = {}
        self.bin_order.append(name)
        self.history.append(('add_bin', name))

    def stock(self, bin_name, part, count):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        previous_count = self.bins[bin_name].get(part, 0)
        self.bins[bin_name][part] = previous_count + count
        self.history.append(('stock', bin_name, part, previous_count, count))

    def take(self, bin_name, part, count):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            return
        if part not in self.bins[bin_name] or self.bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part} in bin '{bin_name}'")
        previous_count = self.bins[bin_name][part]
        self.bins[bin_name][part] -= count
        if self.bins[bin_name][part] == 0:
            del self.bins[bin_name][part]
        self.history.append(('take', bin_name, part, previous_count, count))

    def merge_bins(self, source, into):
        if source not in self.bins or into not in self.bins:
            raise KeyError(f"One or both bins '{source}' and '{into}' do not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        source_parts = self.bins[source].copy()
        del self.bins[source]
        self.bin_order.remove(source)
        self.history.append(('merge_bins', source, into, source_parts))

    def scrap_bin(self, name):
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        bin_parts = self.bins[name].copy()
        del self.bins[name]
        self.bin_order.remove(name)
        self.history.append(('scrap_bin', name, bin_parts))

    def get_count(self, bin_name, part):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self.bins[bin_name].get(part, 0)

    def get_parts(self, bin_name):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return sorted(self.bins[bin_name].keys())

    def get_bins(self):
        return self.bin_order

    def undo(self):
        if not self.history:
            raise StoreError("Nothing to undo")
        operation, *args = self.history.pop()
        if operation == 'add_bin':
            name = args[0]
            del self.bins[name]
            self.bin_order.remove(name)
        elif operation == 'stock':
            bin_name, part, previous_count, count = args
            if previous_count == 0:
                del self.bins[bin_name][part]
            else:
                self.bins[bin_name][part] = previous_count
        elif operation == 'take':
            bin_name, part, previous_count, count = args
            self.bins[bin_name][part] = previous_count + count
        elif operation == 'merge_bins':
            source, into, source_parts = args
            self.bins[source] = source_parts
            self.bin_order.insert(self.bin_order.index(into), source)
        elif operation == 'scrap_bin':
            name, bin_parts = args
            self.bins[name] = bin_parts
            self.bin_order.append(name)
