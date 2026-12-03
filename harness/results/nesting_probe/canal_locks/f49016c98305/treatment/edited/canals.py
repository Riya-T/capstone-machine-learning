import copy
from collections import namedtuple

class CanalError(Exception):
    pass

class Operation:
    def undo(self, network):
        raise NotImplementedError

class AddLockOperation(Operation):
    def __init__(self, name):
        self.name = name

    def undo(self, network):
        network._locks.remove(self.name)
        del network._channels[self.name]

class ConnectOperation(Operation):
    def __init__(self, first, second):
        self.first = first
        self.second = second

    def undo(self, network):
        network._disconnect(self.first, self.second)

class DisconnectOperation(Operation):
    def __init__(self, first, second):
        self.first = first
        self.second = second

    def undo(self, network):
        network._connect(self.first, self.second)

class CloseLockOperation(Operation):
    def __init__(self, name, channels):
        self.name = name
        self.channels = channels

    def undo(self, network):
        network._locks.append(self.name)
        network._channels[self.name] = self.channels
        for other in self.channels:
            network._connect(self.name, other)

class MergeLocksOperation(Operation):
    def __init__(self, source, into, moved_channels):
        self.source = source
        self.into = into
        self.moved_channels = moved_channels

    def undo(self, network):
        for other in self.moved_channels:
            network._disconnect(network.into, other)
            network._connect(self.source, other)
        network._locks.append(self.source)
        network._channels[self.source] = self.moved_channels

class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}
        self._history = []

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        operation = AddLockOperation(name)
        self._execute(operation)
        self._history.append(operation)

    def connect(self, first: str, second: str) -> None:
        operation = ConnectOperation(first, second)
        self._execute(operation)
        self._history.append(operation)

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
        operation = DisconnectOperation(first, second)
        self._execute(operation)
        self._history.append(operation)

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
        channels = copy.copy(self._channels[name])
        operation = CloseLockOperation(name, channels)
        self._execute(operation)
        self._history.append(operation)
        return len(channels)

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

        moved_channels = []
        for other in copy.copy(self._channels[source]):
            self._disconnect(source, other)
            if other != into and other not in self._channels[into]:
                self._connect(into, other)
                moved_channels.append(other)

        operation = MergeLocksOperation(source, into, moved_channels)
        self._execute(operation)
        self._history.append(operation)
        return len(moved_channels)

    def _execute(self, operation):
        try:
            operation.undo(self)
        except Exception as e:
            raise CanalError(f"Operation failed: {e}")

    def undo(self) -> None:
        if not self._history:
            raise CanalError("Nothing to undo")
        operation = self._history.pop()
        operation.undo(self)

    def get_locks(self) -> list[str]:
        return list(self._locks)

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return list(self._channels[name])
