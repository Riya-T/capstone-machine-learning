import copy


class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._locks.append(name)
        self._channels[name] = []

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)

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
        return self._close_lock(name)

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")

        channels = copy.copy(self._channels[name])
        for other in channels:
            self._disconnect(name, other)
        self._locks.remove(name)
        del self._channels[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself.")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")

        moved = 0
        for other in copy.copy(self._channels[source]):
            self._disconnect(source, other)
            if other != into and other not in self._channels[into]:
                self._connect(into, other)
                moved += 1

        self._close_lock(source)
        return moved

    def get_locks(self) -> list[str]:
        return list(self._locks)

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return list(self._channels[name])
