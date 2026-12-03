import copy


class StoreError(Exception):
    pass


class NotEnoughParts(StoreError):
    pass


class PartsStore:
    def __init__(self):
        self._bins = {}
        self._bin_order = []
        self._undo_stack = []

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise StoreError(f"Bin '{name}' already exists")
        self._undo_stack.append(('add_bin', (name,), None))
        self._bins[name] = {}
        self._bin_order.append(name)

    def stock(self, bin_name: str, part: str, count: int) -> None:
        self._stock(bin_name, part, count)

    def _stock(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        previous_count = self._bins[bin_name].get(part, 0)
        self._undo_stack.append(('_stock', (bin_name, part, previous_count), None))
        self._bins[bin_name][part] = previous_count + count

    def take(self, bin_name: str, part: str, count: int) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if count < 0:
            return
        if part not in self._bins[bin_name] or self._bins[bin_name][part] < count:
            raise NotEnoughParts(f"Not enough {part}s in bin '{bin_name}'")
        previous_count = self._bins[bin_name][part]
        self._undo_stack.append(('take', (bin_name, part, previous_count), None))
        self._bins[bin_name][part] -= count
        if self._bins[bin_name][part] == 0:
            del self._bins[bin_name][part]

    def merge_bins(self, source: str, into: str) -> int:
        if source not in self._bins or into not in self._bins:
            raise KeyError(f"Bin '{source}' or '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a bin into itself")
        moved_parts = 0
        source_parts = copy.deepcopy(self._bins[source])
        self._undo_stack.append(('merge_bins', (source, into, source_parts), None))
        for part, count in source_parts.items():
            self.stock(into, part, count)
            moved_parts += count
        del self._bins[source]
        self._bin_order.remove(source)
        return moved_parts

    def scrap_bin(self, name: str) -> int:
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' does not exist")
        parts = sum(self._bins[name].values())
        self._undo_stack.append(('scrap_bin', (name, copy.deepcopy(self._bins[name])), None))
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
        if not self._undo_stack:
            raise StoreError("Nothing to undo")
        action, args, kwargs = self._undo_stack.pop()
        if action == 'add_bin':
            self._undo_add_bin(*args)
        elif action == '_stock':
            self._undo_stock(*args)
        elif action == 'take':
            self._undo_take(*args)
        elif action == 'merge_bins':
            self._undo_merge_bins(*args)
        elif action == 'scrap_bin':
            self._undo_scrap_bin(*args)

    def _undo_add_bin(self, name: str) -> None:
        del self._bins[name]
        self._bin_order.remove(name)

    def _undo_stock(self, bin_name: str, part: str, previous_count: int) -> None:
        if previous_count == 0:
            del self._bins[bin_name][part]
        else:
            self._bins[bin_name][part] = previous_count

    def _undo_take(self, bin_name: str, part: str, previous_count: int) -> None:
        if previous_count == 0:
            self._bins[bin_name][part] = 1
        else:
            self._bins[bin_name][part] = previous_count

    def _undo_merge_bins(self, source: str, into: str, source_parts: dict) -> None:
        for part, count in self._bins[into].items():
            if part in source_parts:
                source_parts[part] += count
            else:
                source_parts[part] = count
        self._bins[source] = source_parts
        self._bin_order.insert(self._bin_order.index(into), source)

    def _undo_scrap_bin(self, name: str, parts: dict) -> None:
        self._bins[name] = parts
        self._bin_order.insert(0, name)
