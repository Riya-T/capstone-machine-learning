class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._bin_order = []

    def add_bin(self, name):
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._bins[name] = {}
        self._bin_order.append(name)

    def stock(self, bin_name, part, count):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        self._bins[bin_name][part] = self._bins[bin_name].get(part, 0) + count

    def take(self, bin_name, part, count):
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            return
        if part not in self._bins[bin_name] or self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part} in bin '{bin_name}'")
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]

    def merge_bins(self, source, into):
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"One or both bins '{source}' and '{into}' do not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        total_parts = 0
        for part, count in self._bins[source].items():
            if part in self._bins[into]:
                self._bins[into][part] += count
            else:
                self._bins[into][part] = count
            total_parts += count
        del self._bins[source]
        self._bin_order.remove(source)
        return total_parts

    def scrap_bin(self, name):
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        total_parts = sum(self._bins[name].values())
        del self._bins[name]
        self._bin_order.remove(name)
        return total_parts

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
