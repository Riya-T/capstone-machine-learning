"""Canal locks network implementation."""

from typing import Dict, List, Tuple


class CanalError(Exception):
    """Custom exception for canal network errors."""


class CanalNetwork:
    def __init__(self):
        self._locks: Dict[str, List[str]] = {}
        self._undo_stack: List[Tuple[str, List[Tuple[str, List[str]]]]] = []

    def _record_state(self, method: str, state: List[Tuple[str, List[str]]]) -> None:
        self._undo_stack.append((method, state))

    def _get_state(self) -> List[Tuple[str, List[str]]]:
        return [(name, channels[:]) for name, channels in self._locks.items()]

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._record_state('add_lock', self._get_state())
        self._locks[name] = []

    def connect(self, first: str, second: str) -> None:
        self._record_state('connect', self._get_state())
        self._connect(first, second)

    def _connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot connect a lock to itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second not in self._locks[first]:
            self._locks[first].append(second)
            self._locks[second].append(first)

    def disconnect(self, first: str, second: str) -> None:
        self._record_state('disconnect', self._get_state())
        self._disconnect(first, second)

    def _disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot disconnect a lock from itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second in self._locks[first]:
            self._locks[first].remove(second)
            self._locks[second].remove(first)

    def close_lock(self, name: str) -> int:
        self._record_state('close_lock', self._get_state())
        return self._close_lock(name)

    def _close_lock(self, name: str) -> int:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        channels = self._locks[name][:]
        for x in channels:
            self.disconnect(name, x)
        del self._locks[name]
        return len(channels)

    def merge_locks(self, source: str, into: str) -> int:
        self._record_state('merge_locks', self._get_state())
        if source == into:
            raise ValueError(f"Cannot merge a lock into itself: {source}")
        if source not in self._locks or into not in self._locks:
            raise KeyError(f"One or both locks not found: {source}, {into}")
        moved = 0
        for x in self._locks[source][::]:
            if x != into and x not in self._locks[into]:
                self.disconnect(source, x)
                self.connect(into, x)
                moved += 1
        self.close_lock(source)
        return moved

    def undo(self) -> None:
        if not self._undo_stack:
            raise CanalError("Nothing to undo.")
        method, state = self._undo_stack.pop()
        self._locks = {name: channels[:] for name, channels in state}

    def get_locks(self) -> List[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> List[str]:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        return self._locks[name]
