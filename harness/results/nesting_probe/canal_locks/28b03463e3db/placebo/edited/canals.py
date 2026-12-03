import copy

class CanalError(Exception):
    pass

class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}
        self._undo_stack = []

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._locks.append(name)
        self._channels[name] = []
        self._undo_stack.append(('add_lock', name))

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)
        self._undo_stack.append(('connect', first, second))

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._channels or second not in self._channels:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            return
        self._channels[first].append(second)
        self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)
        self._undo_stack.append(('disconnect', first, second))

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._channels or second not in self._channels:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            return
        self._channels[first].remove(second)
        self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        num_channels = self._close_lock(name)
        self._undo_stack.append(('close_lock', name, copy.copy(self._channels[name])))
        return num_channels

    def _close_lock(self, name: str) -> int:
        if name not in self._channels:
            raise KeyError(f"Lock '{name}' is not in use.")
        channels = copy.copy(self._channels[name])
        for channel in channels:
            self.disconnect(name, channel)
        self._locks.remove(name)
        del self._channels[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself.")
        if source not in self._channels or into not in self._channels:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")
        moved_channels = 0
        original_into_channels = copy.copy(self._channels[into])
        for channel in copy.copy(self._channels[source]):
            if channel != into and channel not in self._channels[into]:
                self.disconnect(source, channel)
                self.connect(into, channel)
                moved_channels += 1
        self.close_lock(source)
        self._undo_stack.append(('merge_locks', source, into, original_into_channels, moved_channels))
        return moved_channels

    def get_locks(self) -> list[str]:
        return self._locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self._channels:
            raise KeyError(f"Lock '{name}' is not in use.")
        return self._channels[name]

    def undo(self) -> None:
        if not self._undo_stack:
            raise CanalError("Nothing to undo.")
        operation = self._undo_stack.pop()
        match operation:
            case ('add_lock', name):
                self._locks.remove(name)
                del self._channels[name]
            case ('connect', first, second):
                self._disconnect(first, second)
            case ('disconnect', first, second):
                self._connect(first, second)
            case ('close_lock', name, channels):
                self._locks.append(name)
                self._channels[name] = channels
            case ('merge_locks', source, into, original_into_channels, moved_channels):
                self._channels[into] = original_into_channels
                for channel in original_into_channels:
                    if channel != into and channel not in self._channels[source]:
                        self.disconnect(into, channel)
                        self.connect(source, channel)
                self._locks.append(source)
                self._channels[source] = copy.copy(original_into_channels)
                for channel in self._channels[source]:
                    self._channels[channel].append(source)
                for channel in original_into_channels:
                    if channel != into and channel not in self._channels[source]:
                        self._channels[channel].append(into)
