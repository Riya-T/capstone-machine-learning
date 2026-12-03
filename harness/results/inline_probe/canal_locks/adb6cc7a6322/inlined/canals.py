"""Canal locks network implementation."""

from typing import Dict, List


class CanalError(Exception):
    """Custom exception for canal network errors."""


class CanalNetwork:
    def __init__(self):
        self._locks: Dict[str, List[str]] = {}

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._locks[name] = []

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot connect a lock to itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second not in self._locks[first]:
            self._locks[first].append(second)
            self._locks[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot disconnect a lock from itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second in self._locks[first]:
            self._locks[first].remove(second)
            self._locks[second].remove(first)

    def close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        channels = self._locks[name][:]
        for x in channels:
            if name == x:
                raise ValueError(f'Cannot disconnect a lock from itself: {name}')
            if name not in self._locks or x not in self._locks:
                raise KeyError(f'One or both locks not found: {name}, {x}')
            if x in self._locks[name]:
                self._locks[name].remove(x)
                self._locks[x].remove(name)
        del self._locks[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError(f"Cannot merge a lock into itself: {source}")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One or both locks not found: {source}, {into}")
        moved = 0
        for x in self._locks[source][::]:
            if x != into and x not in self._locks[into]:
                if source == x:
                    raise ValueError(f'Cannot disconnect a lock from itself: {source}')
                if source not in self._locks or x not in self._locks:
                    raise KeyError(f'One or both locks not found: {source}, {x}')
                if x in self._locks[source]:
                    self._locks[source].remove(x)
                    self._locks[x].remove(source)
                if into == x:
                    raise ValueError(f'Cannot connect a lock to itself: {into}')
                if into not in self._locks or x not in self._locks:
                    raise KeyError(f'One or both locks not found: {into}, {x}')
                if x not in self._locks[into]:
                    self._locks[into].append(x)
                    self._locks[x].append(into)
                moved += 1
        if source not in self._locks:
            raise KeyError(f'Lock not found: {source}')
        channels = self._locks[source][:]
        for x_close_lock in channels:
            if source == x_close_lock:
                raise ValueError(f'Cannot disconnect a lock from itself: {source}')
            if source not in self._locks or x_close_lock not in self._locks:
                raise KeyError(f'One or both locks not found: {source}, {x_close_lock}')
            if x_close_lock in self._locks[source]:
                self._locks[source].remove(x_close_lock)
                self._locks[x_close_lock].remove(source)
        del self._locks[source]
        return moved

    def get_locks(self) -> List[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> List[str]:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        return self._locks[name]
