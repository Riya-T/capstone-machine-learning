"""Canal locks network implementation."""

from typing import Dict, List, Tuple


class CanalError(Exception):
    """Custom exception for canal network errors."""


class CanalNetwork:
    def __init__(self):
        self._locks: Dict[str, List[str]] = {}
        self._undo_stack: List[Tuple[str, ...]] = []

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._locks[name] = []
        self._undo_stack.append(('add_lock', name))

    def connect(self, first: str, second: str) -> None:
        self._connect(first, second)
        self._undo_stack.append(('connect', first, second))

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot connect a lock to itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second not in self._locks[first]:
            self._locks[first].append(second)
            self._locks[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._disconnect(first, second)
        self._undo_stack.append(('disconnect', first, second))

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot disconnect a lock from itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second in self._locks[first]:
            self._locks[first].remove(second)
            self._locks[second].remove(first)

    def close_lock(self, name: str) -> int:
        channels = self._locks[name][:]
        count = self._close_lock(name)
        self._undo_stack.append(('close_lock', name, channels, count))
        return count

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        channels = self._locks[name][:]
        for x in channels:
            self._disconnect(name, x)
        del self._locks[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError(f"Cannot merge a lock into itself: {source}")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One or both locks not found: {source}, {into}")
        moved = 0
        source_channels = self._locks[source][:]
        for x in source_channels[::]:
            if x != into and x not in self._locks[into]:
                self._disconnect(source, x)
                self._connect(into, x)
                moved += 1
        self._close_lock(source)
        self._undo_stack.append(('merge_locks', source, into, source_channels, moved))
        return moved

    def get_locks(self) -> List[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> List[str]:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        return self._locks[name]

    def undo(self) -> None:
        if not self._undo_stack:
            raise CanalError("Nothing to undo.")
        action = self._undo_stack.pop()
        match action:
            case ('add_lock', name):
                del self._locks[name]
            case ('connect', first, second):
                self._disconnect(first, second)
            case ('disconnect', first, second):
                self._connect(first, second)
            case ('close_lock', name, channels, count):
                self._locks[name] = channels
                for x in channels:
                    self._connect(name, x)
            case ('merge_locks', source, into, source_channels, moved):
                for x in self._locks[into][::]:
                    if x != source and x not in source_channels:
                        self._disconnect(into, x)
                        self._connect(source, x)
                self._locks[source] = source_channels
                for x in source_channels:
                    self._connect(source, x)
                self._connect(source, into)
            case _:
                raise ValueError(f"Unknown action: {action}")
