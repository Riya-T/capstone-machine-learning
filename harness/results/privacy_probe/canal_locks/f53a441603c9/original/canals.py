class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self.locks = {}
        self.channels = {}

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock '{name}' already exists")
        self.locks[name] = []
        self.channels[name] = []

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second not in self.channels[first]:
            self.channels[first].append(second)
        if first not in self.channels[second]:
            self.channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second in self.channels[first]:
            self.channels[first].remove(second)
        if first in self.channels[second]:
            self.channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        channels = self.channels[name]
        del self.locks[name]
        del self.channels[name]
        for channel in channels:
            self.channels[channel].remove(name)
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One or both locks are not in use")
        moved_channels = 0
        for channel in list(self.channels[source]):
            if channel == into or channel in self.channels[into]:
                continue
            self.channels[source].remove(channel)
            self.channels[channel].remove(source)
            self.channels[channel].append(into)
            self.channels[into].append(channel)
            moved_channels += 1
        channels = self.channels[source]
        del self.locks[source]
        del self.channels[source]
        for channel in channels:
            self.channels[channel].remove(source)
        return moved_channels

    def get_locks(self) -> list[str]:
        return list(self.locks.keys())

    def get_channels(self, name: str) -> list[str]:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        return list(self.channels[name])
