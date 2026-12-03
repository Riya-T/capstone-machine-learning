class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self.locks = {}
        self.channels = {}
        self.history = []  # History of operations

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock '{name}' already exists")
        self.locks[name] = []
        self.channels[name] = []
        self.history.append(('add_lock', name))

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second not in self.channels[first]:
            self.channels[first].append(second)
        if first not in self.channels[second]:
            self.channels[second].append(first)
        self.history.append(('connect', first, second))

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        if second in self.channels[first]:
            self.channels[first].remove(second)
        if first in self.channels[second]:
            self.channels[second].remove(first)
        self.history.append(('disconnect', first, second))

    def close_lock(self, name: str) -> int:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        channels = self.channels[name].copy()
        del self.locks[name]
        del self.channels[name]
        for channel in channels:
            self.channels[channel].remove(name)
        self.history.append(('close_lock', name, channels, list(self.locks.keys())))
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One or both locks are not in use")
        moved_channels = 0
        source_channels = self.channels[source].copy()
        into_channels = self.channels[into].copy()
        for channel in list(self.channels[source]):
            if channel == into or channel in self.channels[into]:
                continue
            self.channels[source].remove(channel)
            self.channels[channel].remove(source)
            self.channels[channel].append(into)
            self.channels[into].append(channel)
            moved_channels += 1
        channels = self.channels[source].copy()
        del self.locks[source]
        del self.channels[source]
        for channel in channels:
            self.channels[channel].remove(source)
        self.history.append(('merge_locks', source, into, source_channels, into_channels))
        return moved_channels

    def get_locks(self) -> list[str]:
        return list(self.locks.keys())

    def get_channels(self, name: str) -> list[str]:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        return list(self.channels[name])

    def undo(self) -> None:
        if not self.history:
            raise CanalError("Nothing to undo")
        operation, *args = self.history.pop()
        if operation == 'add_lock':
            name = args[0]
            del self.locks[name]
            del self.channels[name]
        elif operation == 'connect':
            first, second = args
            self.disconnect(first, second)
        elif operation == 'disconnect':
            first, second = args
            self.connect(first, second)
        elif operation == 'close_lock':
            name, channels, locks = args
            self.locks[name] = channels
            self.channels[name] = channels
            for channel in channels:
                if channel not in self.channels:
                    self.channels[channel] = []
                self.channels[channel].append(name)
        elif operation == 'merge_locks':
            source, into, source_channels, into_channels = args
            self.locks[source] = source_channels
            self.channels[source] = source_channels
            for channel in source_channels:
                if channel not in self.channels:
                    self.channels[channel] = []
                self.channels[channel].append(source)
            for channel in into_channels:
                if channel in self.channels[into]:
                    self.channels[into].remove(channel)
                if channel not in self.channels[source]:
                    self.channels[source].append(channel)
