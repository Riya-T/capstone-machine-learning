class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self.bins = {}
        self.bin_order = []

    def add_bin(self, name):
        if name in self.bins:
            raise StoreError(f"Bin '{name}' already exists")
        self.bins[name] = {}
        self.bin_order.append(name)

    def stock(self, bin_name, part, count):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self.bins[bin_name][part] = self.bins[bin_name].get(part, 0) + count

    def take(self, bin_name, part, count):
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            return
        if part not in self.bins[bin_name] or self.bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part} in bin '{bin_name}'")
        self.bins[bin_name][part] -= count
        if self.bins[bin_name][part] == 0:
            del self.bins[bin_name][part]

    def merge_bins(self, source, into):
        if source not in self.bins or into not in self.bins:
            raise KeyError(f"One or both bins '{source}' and '{into}' do not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        total_parts = 0
        for part, count in self.bins[source].items():
            if part in self.bins[into]:
                self.bins[into][part] += count
            else:
                self.bins[into][part] = count
            total_parts += count
        del self.bins[source]
        self.bin_order.remove(source)
        return total_parts

    def scrap_bin(self, name):
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        total_parts = sum(self.bins[name].values())
        del self.bins[name]
        self.bin_order.remove(name)
        return total_parts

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
