class CanalError(Exception):
    pass


class CanalNetwork:
    def __init__(self):
        self._locks = {}
        self._channels = {}
        self._history = []
        self._in_transaction = False

    def _record_operation(self, method_name, args):
        if self._in_transaction:
            return
        # Record the current state before the operation
        current_state = {
            '_locks': self._locks.copy(),
            '_channels': self._channels.copy()
        }
        self._history.append((method_name, args, current_state))

    def _begin_transaction(self):
        self._in_transaction = True

    def _end_transaction(self):
        self._in_transaction = False

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' already exists")
        self._record_operation('add_lock', (name,))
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
        self._record_operation('connect', (first, second))

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self._locks or second not in self._locks:
            raise KeyError("One or both locks are not in use")
        if second in self._channels[first]:
            self._channels[first].remove(second)
        if first in self._channels[second]:
            self._channels[second].remove(first)
        self._record_operation('disconnect', (first, second))

    def close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError("Lock is not in use")
        channels = self._channels[name]
        del self._locks[name]
        del self._channels[name]
        for channel in channels:
            self._channels[channel].remove(name)
        self._record_operation('close_lock', (name,))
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
        self._record_operation('merge_locks', (source, into))
        return moved_channels

    def undo(self) -> None:
        if not self._history:
            raise CanalError("Nothing to undo")
        method_name, args, previous_state = self._history.pop()
        # Restore the network to its previous state
        self._locks = previous_state['_locks']
        self._channels = previous_state['_channels']

    def get_locks(self) -> list[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError("Lock is not in use")
        return list(self._channels[name])
