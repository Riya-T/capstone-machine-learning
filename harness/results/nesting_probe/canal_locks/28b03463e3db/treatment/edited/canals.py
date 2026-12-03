import copy

class CanalError(Exception):
    pass

class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}
        self._history = []

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._save_state()
        self._locks.append(name)
        self._channels[name] = []

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._channels or second not in self._channels:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            return
        self._save_state()
        self._channels[first].append(second)
        self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._channels or second not in self._channels:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            return
        self._save_state()
        self._channels[first].remove(second)
        self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        return self._close_lock(name)

    def _close_lock(self, name: str) -> int:
        if name not in self._channels:
            raise KeyError(f"Lock '{name}' is not in use.")
        self._save_state()
        channels = copy.copy(self._channels[name])
        for channel in channels:
            self._disconnect(name, channel)
        self._locks.remove(name)
        del self._channels[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself.")
        if source not in self._channels or into not in self._channels:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")
        self._save_state()
        moved_channels = 0
        for channel in copy.copy(self._channels[source]):
            if channel != into and channel not in self._channels[into]:
                self._disconnect(source, channel)
                self._connect(into, channel)
                moved_channels += 1
        self._close_lock(source)
        return moved_channels

    def undo(self) -> None:
        if not self._history:
            raise CanalError("Nothing to undo.")
        self._locks, self._channels = self._history.pop()

    def _save_state(self) -> None:
        self._history.append((copy.copy(self._locks), copy.deepcopy(self._channels)))

    def get_locks(self) -> list[str]:
        return self._locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self._channels:
            raise KeyError(f"Lock '{name}' is not in use.")
        return self._channels[name]
