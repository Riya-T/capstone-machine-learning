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
        self._locks.append(name)
        self._channels[name] = []
        self._history.append(('add_lock', [name], self._locks, copy.deepcopy(self._channels)))

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)
        self._history.append(('connect', [first, second], self._locks, copy.deepcopy(self._channels)))

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            return

        self._channels[first].append(second)
        self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)
        self._history.append(('disconnect', [first, second], self._locks, copy.deepcopy(self._channels)))

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            return

        self._channels[first].remove(second)
        self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        channels_count = self._close_lock(name)
        self._history.append(('close_lock', [name], self._locks, copy.deepcopy(self._channels)))
        return channels_count

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")

        channels = copy.copy(self._channels[name])
        for other in channels:
            self.disconnect(name, other)
        self._locks.remove(name)
        del self._channels[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        moved = self._merge_locks(source, into)
        self._history.append(('merge_locks', [source, into], self._locks, copy.deepcopy(self._channels)))
        return moved

    def _merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself.")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")

        moved = 0
        for other in copy.copy(self._channels[source]):
            self.disconnect(source, other)
            if other != into and other not in self._channels[into]:
                self.connect(into, other)
                moved += 1

        self.close_lock(source)
        return moved

    def get_locks(self) -> list[str]:
        return list(self._locks)

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return list(self._channels[name])

    def undo(self) -> None:
        if not self._history:
            raise CanalError("Nothing to undo")
        operation, args, locks, channels = self._history.pop()
        if operation == 'add_lock':
            self._close_lock(args[0])
        elif operation == 'connect':
            self._disconnect(args[0], args[1])
        elif operation == 'disconnect':
            self._connect(args[0], args[1])
        elif operation == 'close_lock':
            self._undo_close_lock(args[0], locks, channels)
        elif operation == 'merge_locks':
            self._undo_merge_locks(args[0], args[1], channels)
        else:
            raise CanalError("Unknown operation")

    def _undo_close_lock(self, name: str, locks: list[str], channels: dict[str, list[str]]) -> None:
        self._locks = locks
        self._channels = channels
        self._locks.append(name)
        self._channels[name] = []

    def _undo_merge_locks(self, source: str, into: str, channels: dict[str, list[str]]) -> None:
        self._channels = channels
        self._locks.append(source)
        for other in copy.copy(self._channels[into]):
            self.disconnect(into, other)
            if other != source and other not in self._channels[source]:
                self.connect(source, other)
