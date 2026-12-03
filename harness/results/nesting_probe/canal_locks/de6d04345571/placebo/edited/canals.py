import copy

class CanalError(Exception):
    pass

class Operation:
    def __init__(self, method_name, *args, **kwargs):
        self.method_name = method_name
        self.args = args
        self.kwargs = kwargs
        self.locks_before = None
        self.channels_before = None

    def undo(self, network):
        if self.method_name == 'add_lock':
            network.locks.pop(self.args[0])
            network.channels.pop(self.args[0])
        elif self.method_name == 'connect':
            network._disconnect(*self.args)
        elif self.method_name == 'disconnect':
            network._connect(*self.args)
        elif self.method_name == 'close_lock':
            network.locks[self.args[0]] = self.locks_before[self.args[0]]
            network.channels[self.args[0]] = self.channels_before[self.args[0]]
            for lock, channels in self.channels_before.items():
                if lock != self.args[0]:
                    network.channels[lock] = channels
        elif self.method_name == 'merge_locks':
            network.locks[self.args[0]] = self.locks_before[self.args[0]]
            network.channels[self.args[0]] = self.channels_before[self.args[0]]
            network.locks[self.args[1]] = self.locks_before[self.args[1]]
            network.channels[self.args[1]] = self.channels_before[self.args[1]]
            for lock, channels in self.channels_before.items():
                if lock != self.args[0] and lock != self.args[1]:
                    network.channels[lock] = channels

class CanalNetwork:
    def __init__(self):
        self.locks = {}
        self.channels = {}
        self.history = []

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock {name} is already in use")
        self.locks[name] = []
        self.channels[name] = []
        self.history.append(Operation('add_lock', name))

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)
        self.history.append(Operation('connect', first, second))

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One of the locks is not in use")
        if second in self.channels[first]:
            return
        self.channels[first].append(second)
        self.channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)
        self.history.append(Operation('disconnect', first, second))

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One of the locks is not in use")
        if second not in self.channels[first]:
            return
        self.channels[first].remove(second)
        self.channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        count = len(self.channels[name])
        for other in copy.copy(self.channels[name]):
            self.disconnect(name, other)
        del self.locks[name]
        del self.channels[name]
        self.history.append(Operation('close_lock', name))
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One of the locks is not in use")
        count = 0
        for other in copy.copy(self.channels[source]):
            self.disconnect(source, other)
            if other != into and other not in self.channels[into]:
                self.connect(into, other)
                count += 1
        del self.locks[source]
        del self.channels[source]
        self.history.append(Operation('merge_locks', source, into))
        return count

    def get_locks(self) -> list[str]:
        return list(self.locks.keys())

    def get_channels(self, name: str) -> list[str]:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        return list(self.channels[name])

    def undo(self) -> None:
        if not self.history:
            raise CanalError("Nothing to undo")
        operation = self.history.pop()
        operation.undo(self)
