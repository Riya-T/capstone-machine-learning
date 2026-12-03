import copy

class CanalError(Exception):
    pass

class CanalNetwork:
    def __init__(self):
        self._locks = []
        self._channels = {}
        self._operation_stack = []

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._record_operation("add_lock", (name,))
        self._locks.append(name)
        self._channels[name] = []

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            self._record_operation("connect", (first, second))
            self._channels[first].append(second)
            self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            self._record_operation("disconnect", (first, second))
            self._channels[first].remove(second)
            self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        return self._close_lock(name)

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        count = len(self._channels[name])
        self._record_operation("close_lock", (name,), copy.deepcopy(self._locks), copy.deepcopy(self._channels))
        for other in copy.copy(self._channels[name]):
            self._disconnect(name, other)
        del self._channels[name]
        self._locks.remove(name)
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock with itself.")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")
        self._record_operation("merge_locks", (source, into), copy.deepcopy(self._locks), copy.deepcopy(self._channels))
        count = 0
        for other in copy.copy(self._channels[source]):
            self._disconnect(source, other)
            if other != into and other not in self._channels[into]:
                self._connect(into, other)
                count += 1
        self._close_lock(source)
        return count

    def get_locks(self) -> list[str]:
        return self._locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return self._channels[name]

    def _record_operation(self, method_name: str, args: tuple, locks_before=None, channels_before=None) -> None:
        if locks_before is None:
            locks_before = copy.deepcopy(self._locks)
        if channels_before is None:
            channels_before = copy.deepcopy(self._channels)
        self._operation_stack.append((method_name, args, locks_before, channels_before))

    def undo(self) -> None:
        if not self._operation_stack:
            raise CanalError("Nothing left to undo.")
        method_name, args, locks_before, channels_before = self._operation_stack.pop()
        if method_name == "add_lock":
            self._undo_add_lock(args, locks_before, channels_before)
        elif method_name == "connect":
            self._undo_connect(args, locks_before, channels_before)
        elif method_name == "disconnect":
            self._undo_disconnect(args, locks_before, channels_before)
        elif method_name == "close_lock":
            self._undo_close_lock(args, locks_before, channels_before)
        elif method_name == "merge_locks":
            self._undo_merge_locks(args, locks_before, channels_before)

    def _undo_add_lock(self, args, locks_before, channels_before):
        name, = args
        self._locks = locks_before
        del self._channels[name]

    def _undo_connect(self, args, locks_before, channels_before):
        first, second = args
        self._channels[first] = channels_before[first]
        self._channels[second] = channels_before[second]

    def _undo_disconnect(self, args, locks_before, channels_before):
        first, second = args
        self._channels[first] = channels_before[first]
        self._channels[second] = channels_before[second]

    def _undo_close_lock(self, args, locks_before, channels_before):
        name, = args
        self._locks = locks_before
        self._channels = channels_before

    def _undo_merge_locks(self, args, locks_before, channels_before):
        source, into = args
        self._locks = locks_before
        self._channels = channels_before
