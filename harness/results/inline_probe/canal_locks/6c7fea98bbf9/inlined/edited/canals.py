import copy

class CanalError(Exception):
    pass

class CanalNetwork:
    def __init__(self):
        self.locks = []
        self.channels = {}
        self.history = []

    def _record_change(self, action, before_state):
        self.history.append((action, before_state))

    def add_lock(self, name: str) -> None:
        if name in self.locks:
            raise CanalError(f"Lock '{name}' is already in use")
        before_state = {
            'locks': self.locks.copy(),
            'channels': copy.deepcopy(self.channels)
        }
        self._record_change('add_lock', before_state)
        self.locks.append(name)
        self.channels[name] = []

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot connect a lock to itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        before_state = {
            'channels': copy.deepcopy(self.channels)
        }
        self._record_change('connect', before_state)
        if second not in self.channels[first]:
            self.channels[first].append(second)
            self.channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself")
        if first not in self.locks or second not in self.locks:
            raise KeyError("One or both locks are not in use")
        before_state = {
            'channels': copy.deepcopy(self.channels)
        }
        self._record_change('disconnect', before_state)
        if second in self.channels[first]:
            self.channels[first].remove(second)
            self.channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        before_state = {
            'locks': self.locks.copy(),
            'channels': copy.deepcopy(self.channels)
        }
        self._record_change('close_lock', before_state)
        count = len(self.channels[name])
        for other in copy.copy(self.channels[name]):
            if name == other:
                raise ValueError('Cannot disconnect a lock from itself')
            if name not in self.locks or other not in self.locks:
                raise KeyError('One or both locks are not in use')
            if other in self.channels[name]:
                self.channels[name].remove(other)
                self.channels[other].remove(name)
        del self.channels[name]
        self.locks.remove(name)
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock into itself")
        if source not in self.locks or into not in self.locks:
            raise KeyError("One or both locks are not in use")
        before_state = {
            'locks': self.locks.copy(),
            'channels': copy.deepcopy(self.channels)
        }
        self._record_change('merge_locks', before_state)
        count = 0
        for other in copy.copy(self.channels[source]):
            if other != into and other not in self.channels[into]:
                if source == other:
                    raise ValueError('Cannot disconnect a lock from itself')
                if source not in self.locks or other not in self.locks:
                    raise KeyError('One or both locks are not in use')
                if other in self.channels[source]:
                    self.channels[source].remove(other)
                    self.channels[other].remove(source)
                if into == other:
                    raise ValueError('Cannot connect a lock to itself')
                if into not in self.locks or other not in self.locks:
                    raise KeyError('One or both locks are not in use')
                if other not in self.channels[into]:
                    self.channels[into].append(other)
                    self.channels[other].append(into)
                count += 1
        if source not in self.locks:
            raise KeyError('Lock is not in use')
        count_close_lock = len(self.channels[source])
        for other_close_lock in copy.copy(self.channels[source]):
            if source == other_close_lock:
                raise ValueError('Cannot disconnect a lock from itself')
            if source not in self.locks or other_close_lock not in self.locks:
                raise KeyError('One or both locks are not in use')
            if other_close_lock in self.channels[source]:
                self.channels[source].remove(other_close_lock)
                self.channels[other_close_lock].remove(source)
        del self.channels[source]
        self.locks.remove(source)
        return count

    def undo(self) -> None:
        if not self.history:
            raise CanalError("Nothing to undo")
        action, before_state = self.history.pop()
        if action == 'add_lock':
            self.locks = before_state['locks']
            del self.channels[list(before_state['locks'] - set(self.locks))[0]]
        elif action == 'connect':
            self.channels = before_state['channels']
        elif action == 'disconnect':
            self.channels = before_state['channels']
        elif action == 'close_lock':
            self.locks = before_state['locks']
            self.channels = before_state['channels']
        elif action == 'merge_locks':
            self.locks = before_state['locks']
            self.channels = before_state['channels']
        else:
            raise CanalError(f"Unknown action: {action}")

    def get_locks(self) -> list[str]:
        return self.locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self.locks:
            raise KeyError("Lock is not in use")
        return self.channels[name]
