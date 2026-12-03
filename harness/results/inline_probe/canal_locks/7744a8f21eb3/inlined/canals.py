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
        if first == second:
            raise ValueError("Cannot connect a lock to itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second not in self._channels[first]:
            self._channels[first].append(second)
            self._channels[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError("Cannot disconnect a lock from itself.")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One of the locks '{first}' or '{second}' is not in use.")
        if second in self._channels[first]:
            self._channels[first].remove(second)
            self._channels[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        count = len(self._channels[name])
        for other in copy.copy(self._channels[name]):
            if name == other:
                raise ValueError('Cannot disconnect a lock from itself.')
            if name not in self._locks or other not in self._locks:
                raise KeyError(f"One of the locks '{name}' or '{other}' is not in use.")
            if other in self._channels[name]:
                self._channels[name].remove(other)
                self._channels[other].remove(name)
        del self._channels[name]
        self._locks.remove(name)
        return count

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a lock with itself.")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One of the locks '{source}' or '{into}' is not in use.")
        count = 0
        for other in copy.copy(self._channels[source]):
            if source == other:
                raise ValueError('Cannot disconnect a lock from itself.')
            if source not in self._locks or other not in self._locks:
                raise KeyError(f"One of the locks '{source}' or '{other}' is not in use.")
            if other in self._channels[source]:
                self._channels[source].remove(other)
                self._channels[other].remove(source)
            if other != into and other not in self._channels[into]:
                if into == other:
                    raise ValueError('Cannot connect a lock to itself.')
                if into not in self._locks or other not in self._locks:
                    raise KeyError(f"One of the locks '{into}' or '{other}' is not in use.")
                if other not in self._channels[into]:
                    self._channels[into].append(other)
                    self._channels[other].append(into)
                count += 1
        if source not in self._locks:
            raise KeyError(f"Lock '{source}' is not in use.")
        count_close_lock = len(self._channels[source])
        for other_close_lock in copy.copy(self._channels[source]):
            if source == other_close_lock:
                raise ValueError('Cannot disconnect a lock from itself.')
            if source not in self._locks or other_close_lock not in self._locks:
                raise KeyError(f"One of the locks '{source}' or '{other_close_lock}' is not in use.")
            if other_close_lock in self._channels[source]:
                self._channels[source].remove(other_close_lock)
                self._channels[other_close_lock].remove(source)
        del self._channels[source]
        self._locks.remove(source)
        return count

    def get_locks(self) -> list[str]:
        return self._locks

    def get_channels(self, name: str) -> list[str]:
        if name not in self._locks:
            raise KeyError(f"Lock '{name}' is not in use.")
        return self._channels[name]
