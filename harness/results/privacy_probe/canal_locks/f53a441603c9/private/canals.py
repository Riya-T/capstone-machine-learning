class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self._locks = {}
        self._channels = {}

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' already exists")
        self._locks[name] = []
        self._channels[name] = []

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self._locks or second not in self._locks:
            raise KeyError("One or both locks are not in use")
        if second not in self._channels[first]:
            self._channels[first].append(second)
        if first not in self._channels[second]:
            self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self._locks or second not in self._locks:
            raise KeyError("One or both locks are not in use")
        if second in self._channels[first]:
            self._channels[first].remove(second)
        if first in self._channels[second]:
            self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError("Lock is not in use")
        channels = self._channels[name]
        del self._locks[name]
        del self._channels[name]
        for channel in channels:
            self._channels[channel].remove(name)
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self._locks or into not in self._locks:
            raise KeyError("One or both locks are not in use")
        moved_channels = 0
        for channel in list(self._channels[source]):
            if channel == into or channel in self._channels[into]:
                continue
            self._channels[source].remove(channel)
            self._channels[channel].remove(source)
            self._channels[channel].append(into)
            self._channels[into].append(channel)
            moved_channels += 1
        channels = self._channels[source]
        del self._locks[source]
        del self._channels[source]
        for channel in channels:
            self._channels[channel].remove(source)
        return moved_channels

    def get_locks(self) -> list[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError("Lock is not in use")
        return list(self._channels[name])
