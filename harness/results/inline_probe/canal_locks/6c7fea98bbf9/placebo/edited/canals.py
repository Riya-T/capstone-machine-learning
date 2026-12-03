import copy


class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self.locks = []
        self.channels = {}
        self.history = []
        self.snapshots = []

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock '{name}' is already in use")
        self._record_change('add_lock', name)
        self.locks.append(name)
        self.channels[name] = []

    def connect(self, first: str, second: str) -> None:
        self._record_change('connect', (first, second))
        self._connect(first, second)

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second not in self.channels[first]:
            self.channels[first].append(second)
            self.channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._record_change('disconnect', (first, second))
        self._disconnect(first, second)

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second in self.channels[first]:
            self.channels[first].remove(second)
            self.channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        count = self._close_lock(name)
        self._record_change('close_lock', (name, count))
        return count

    def _close_lock(self, name: str) -> int:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        count = len(self.channels[name])
        for other in copy.copy(self.channels[name]):
            self.disconnect(name, other)
        del self.channels[name]
        self.locks.remove(name)
        return count

    def merge_locks(self, source: str, into: str) -> int:
        count = self._merge_locks(source, into)
        self._record_change('merge_locks', (source, into, count))
        return count

    def _merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One or both locks are not in use")
        count = 0
        for other in copy.copy(self.channels[source]):
            if other != into and other not in self.channels[into]:
                self.disconnect(source, other)
                self.connect(into, other)
                count += 1
        self.close_lock(source)
        return count

    def get_locks(self) -> list[str]:
        return self.locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        return self.channels[name]

    def undo(self) -> None:
        if not self.history:
            raise CanalError("Nothing to undo")
        method, args = self.history.pop()
        snapshot = self.snapshots.pop()
        self.locks, self.channels = snapshot
        if method == 'add_lock':
            self._undo_add_lock(args)
        elif method == 'connect':
            self._undo_connect(args)
        elif method == 'disconnect':
            self._undo_disconnect(args)
        elif method == 'close_lock':
            self._undo_close_lock(args)
        elif method == 'merge_locks':
            self._undo_merge_locks(args)

    def _undo_add_lock(self, name: str) -> None:
        self.locks.remove(name)
        del self.channels[name]

    def _undo_connect(self, args: tuple) -> None:
        first, second = args
        self.disconnect(first, second)

    def _undo_disconnect(self, args: tuple) -> None:
        first, second = args
        self.connect(first, second)

    def _undo_close_lock(self, args: tuple) -> None:
        name, count = args
        self.locks.append(name)
        self.channels[name] = []
        for _ in range(count):
            other = self.history.pop()
            self._undo_connect(other)

    def _undo_merge_locks(self, args: tuple) -> None:
        source, into, count = args
        for _ in range(count):
            other = self.history.pop()
            self._undo_connect(other)
        self.locks.append(source)
        self.channels[source] = []

    def _record_change(self, method: str, args: any) -> None:
        snapshot = (copy.deepcopy(self.locks), copy.deepcopy(self.channels))
        self.snapshots.append(snapshot)
        self.history.append((method, copy.deepcopy(args)))
