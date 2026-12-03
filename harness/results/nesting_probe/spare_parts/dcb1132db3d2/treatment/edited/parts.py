import copy

class StoreError(Exception):
    pass

class NotEnoughParts(StoreError):
    pass

class PartsStore:
    def __init__(self):
        self._bins = []
        self._bin_parts = {}
        self._operation_history = []

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists.")
        self._record_operation('add_bin', name)
        self._bins.append(name)
        self._bin_parts[name] = {}

    def stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if part not in self._bin_parts[bin_name]:
            self._bin_parts[bin_name][part] = 0
        self._record_operation('stock', bin_name, part, count)
        self._bin_parts[bin_name][part] += count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        if part not in self._bin_parts[bin_name] or self._bin_parts[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough parts of '{part}' in bin '{bin_name}'.")
        self._record_operation('take', bin_name, part, count)
        self._bin_parts[bin_name][part] -= count

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"One or both of bins '{source}' and '{into}' do not exist.")
        if source == into:
            raise ValueError("Cannot merge a bin into itself.")
        parts_to_move = copy.deepcopy(self._bin_parts[source])
        self._record_operation('merge_bins', source, into, parts_to_move)
        for part, count in parts_to_move.items():
            if part not in self._bin_parts[into]:
                self._bin_parts[into][part] = 0
            self._bin_parts[into][part] += count
        self._scrap_bin(source)
        return sum(parts_to_move.values())

    def scrap_bin(self, name: str) -> int:
        parts_to_scrap = self._scrap_bin(name)
        self._record_operation('scrap_bin', name, parts_to_scrap)
        return parts_to_scrap

    def _scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist.")
        parts_to_scrap = sum(self._bin_parts[name].values())
        self._bin_parts.pop(name)
        self._bins.remove(name)
        return parts_to_scrap

    def get_count(self, bin_name: str, part: str) -> int:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        return self._bin_parts[bin_name].get(part, 0)

    def get_parts(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist.")
        return sorted(part for part in self._bin_parts[bin_name] if self._bin_parts[bin_name][part] > 0)

    def get_bins(self) -> list[str]:
        return self._bins.copy()

    def undo(self) -> None:
        if not self._operation_history:
            raise StoreError("Nothing to undo.")
        operation = self._operation_history.pop()
        method_name, *args = operation
        if method_name == 'add_bin':
            self._undo_add_bin(*args)
        elif method_name == 'stock':
            self._undo_stock(*args)
        elif method_name == 'take':
            self._undo_take(*args)
        elif method_name == 'merge_bins':
            self._undo_merge_bins(*args)
        elif method_name == 'scrap_bin':
            self._undo_scrap_bin(*args)

    def _record_operation(self, method_name, *args):
        if method_name in ['add_bin', 'stock', 'take', 'merge_bins', 'scrap_bin']:
            self._operation_history.append((method_name, *args))

    def _undo_add_bin(self, name: str):
        self._bins.remove(name)
        self._bin_parts.pop(name)

    def _undo_stock(self, bin_name: str, part: str, count: int):
        self._bin_parts[bin_name][part] -= count
        if self._bin_parts[bin_name][part] == 0:
            self._bin_parts[bin_name].pop(part)

    def _undo_take(self, bin_name: str, part: str, count: int):
        self._bin_parts[bin_name][part] += count

    def _undo_merge_bins(self, source: str, into: str, parts_to_move):
        self._bins.insert(self._bins.index(into) + 1, source)
        for part, count in parts_to_move.items():
            if part not in self._bin_parts[source]:
                self._bin_parts[source][part] = 0
            self._bin_parts[source][part] += count
            self._bin_parts[into][part] -= count
            if self._bin_parts[into][part] == 0:
                self._bin_parts[into].pop(part)

    def _undo_scrap_bin(self, name: str, parts_to_scrap):
        self._bins.append(name)
        self._bin_parts[name] = {}
        for part, count in parts_to_scrap.items():
            if part not in self._bin_parts[name]:
                self._bin_parts[name][part] = 0
            self._bin_parts[name][part] = count
