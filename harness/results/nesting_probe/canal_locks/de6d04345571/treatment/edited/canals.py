import copy

class CanalError(Exception):
    pass

class Operation:
    def __init__(self, method_name, *args, **kwargs):
        self.method_name = method_name
        self.args = args
        self.kwargs = kwargs
        self.original_state = None

    def undo(self, network):
        raise NotImplementedError("Subclasses must implement the undo method")

class AddLockOperation(Operation):
    def __init__(self, network, name):
        super().__init__("add_lock", name)
        self.original_state = copy.deepcopy(network.locks)

    def undo(self, network):
        del network.locks[self.args[0]]
        del network.channels[self.args[0]]

class ConnectOperation(Operation):
    def __init__(self, network, first, second):
        super().__init__("connect", first, second)
        self.original_state = {
            "first": copy.deepcopy(network.channels[first]),
            "second": copy.deepcopy(network.channels[second])
        }

    def undo(self, network):
        network.channels[self.args[0]].remove(self.args[1])
        network.channels[self.args[1]].remove(self.args[0])

class DisconnectOperation(Operation):
    def __init__(self, network, first, second):
        super().__init__("disconnect", first, second)
        self.original_state = {
            "first": copy.deepcopy(network.channels[first]),
            "second": copy.deepcopy(network.channels[second])
        }

    def undo(self, network):
        network.channels[self.args[0]].insert(
            self.original_state["first"].index(self.args[1]),
            self.args[1]
        )
        network.channels[self.args[1]].insert(
            self.original_state["second"].index(self.args[0]),
            self.args[0]
        )

class CloseLockOperation(Operation):
    def __init__(self, network, name):
        super().__init__("close_lock", name)
        self.original_state = {
            "locks": copy.deepcopy(network.locks),
            "channels": copy.deepcopy(network.channels)
        }

    def undo(self, network):
        network.locks = self.original_state["locks"]
        network.channels = self.original_state["channels"]

class MergeLocksOperation(Operation):
    def __init__(self, network, source, into):
        super().__init__("merge_locks", source, into)
        self.original_state = {
            "source": copy.deepcopy(network.locks[source]),
            "into": copy.deepcopy(network.locks[into]),
            "channels": copy.deepcopy(network.channels)
        }

    def undo(self, network):
        source_channels = self.original_state["source"]
        into_channels = self.original_state["into"]
        network.locks[self.args[0]] = source_channels
        network.locks[self.args[1]] = into_channels
        network.channels[self.args[0]] = source_channels
        network.channels[self.args[1]] = into_channels

class CanalNetwork:
    def __init__(self):
        self.locks = {}
        self.channels = {}
        self.history = []

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock {name} is already in use")
        operation = AddLockOperation(self, name)
        self.history.append(operation)
        operation.undo(self)
        self.locks[name] = []
        self.channels[name] = []

    def connect(self, first: str, second: str) -> None:
        operation = ConnectOperation(self, first, second)
        self.history.append(operation)
        operation.undo(self)
        self._connect(first, second)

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
        operation = DisconnectOperation(self, first, second)
        self.history.append(operation)
        operation.undo(self)
        self._disconnect(first, second)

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
        operation = CloseLockOperation(self, name)
        self.history.append(operation)
        operation.undo(self)
        count = len(self.channels[name])
        for other in copy.copy(self.channels[name]):
            self._disconnect(name, other)
        del self.locks[name]
        del self.channels[name]
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One of the locks is not in use")
        operation = MergeLocksOperation(self, source, into)
        self.history.append(operation)
        operation.undo(self)
        count = 0
        for other in copy.copy(self.channels[source]):
            self._disconnect(source, other)
            if other != into and other not in self.channels[into]:
                self._connect(into, other)
                count += 1
        del self.locks[source]
        del self.channels[source]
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
