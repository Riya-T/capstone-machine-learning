import copy

class CanalError(Exception):
    pass

class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}
        self._history = []
        self._last_successful_call = None

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._record_state()
        self._locks.append(name)
        self._channels[name] = []
        self._last_successful_call = ('add_lock', name)

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)
        self._last_successful_call = ('connect', first, second)

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            self._channels[first].append(second)
            self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)
        self._last_successful_call = ('disconnect', first, second)

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            self._channels[first].remove(second)
            self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        return self._close_lock(name)

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        self._record_state()
        count = len(self._channels[name])
        for other in copy.copy(self._channels[name]):
            self.disconnect(name, other)
        del self._channels[name]
        self._locks.remove(name)
        self._last_successful_call = ('close_lock', name, count)
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock with itself.")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")
        self._record_state()
        count = 0
        for other in copy.copy(self._channels[source]):
            self.disconnect(source, other)
            if other != into and other not in self._channels[into]:
                self.connect(into, other)
                count += 1
        self.close_lock(source)
        self._last_successful_call = ('merge_locks', source, into, count)
        return count

    def get_locks(self) -> list[str]:
        return self._locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return self._channels[name]

    def undo(self) -> None:
        if not self._history:
            raise CanalError("Nothing to undo.")
        
        self._undo_state()
        self._last_successful_call = None

    def _record_state(self):
        self._history.append((copy.deepcopy(self._locks), copy.deepcopy(self._channels)))

    def _undo_state(self):
        self._locks, self._channels = self._history.pop()
