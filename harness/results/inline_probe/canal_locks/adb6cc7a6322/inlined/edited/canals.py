"""Canal locks network implementation."""

from typing import Dict, List, Tuple


class CanalError(Exception):
    """Custom exception for canal network errors."""


class CanalNetwork:
    def __init__(self):
        self._locks: Dict[str, List[str]] = {}
        self._undo_stack: List[Tuple[str, ...]] = []

    def _record_operation(self, operation: str, *args: Tuple[str, ...]) -> None:
        self._undo_stack.append((operation, args, self._locks.copy()))

    def add_lock(self, name: str) -> None:
        if name in self._locks:
            raise CanalError(f"Lock '{name}' is already in use.")
        self._locks[name] = []
        self._record_operation("add_lock", name)

    def connect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot connect a lock to itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second not in self._locks[first]:
            self._locks[first].append(second)
            self._locks[second].append(first)
            self._record_operation("connect", first, second)

    def disconnect(self, first: str, second: str) -> None:
        if first == second:
            raise ValueError(f"Cannot disconnect a lock from itself: {first}")
        if first not in self._locks or second not in self._locks:
            raise KeyError(f"One or both locks not found: {first}, {second}")
        if second in self._locks[first]:
            original_position = self._locks[first].index(second)
            self._locks[first].remove(second)
            self._locks[second].remove(first)
            self._record_operation("disconnect", first, second, original_position)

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
        self._record_operation("close_lock", name, channels)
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
        self._record_operation("merge_locks", source, into, channels, moved)
        return moved

    def get_locks(self) -> List[str]:
        return list(self._locks.keys())

    def get_channels(self, name: str) -> List[str]:
        if name not in self._locks:
            raise KeyError(f"Lock not found: {name}")
        return self._locks[name]

    def undo(self) -> None:
        if not self._undo_stack:
            raise CanalError("Nothing to undo")
        operation, args, locks_before = self._undo_stack.pop()
        if operation == "add_lock":
            self._undo_add_lock(args[0])
        elif operation == "connect":
            self._undo_connect(args[0], args[1])
        elif operation == "disconnect":
            self._undo_disconnect(args[0], args[1], args[2])
        elif operation == "close_lock":
            self._undo_close_lock(args[0], args[1])
        elif operation == "merge_locks":
            self._undo_merge_locks(args[0], args[1], args[2], args[3])

    def _undo_add_lock(self, name: str) -> None:
        del self._locks[name]

    def _undo_connect(self, first: str, second: str) -> None:
        self._locks[first].remove(second)
        self._locks[second].remove(first)

    def _undo_disconnect(self, first: str, second: str, original_position: int) -> None:
        self._locks[first].insert(original_position, second)
        self._locks[second].append(first)

    def _undo_close_lock(self, name: str, channels: List[str]) -> None:
        self._locks[name] = channels
        for other in self._locks:
            if name not in self._locks[other]:
                self._locks[other].append(name)

    def _undo_merge_locks(self, source: str, into: str, channels: List[str], moved: int) -> None:
        for x in self._locks[into][::]:
            if x != source and x not in self._locks[source]:
                self._locks[source].append(x)
                self._locks[x].append(source)
                self._locks[into].remove(x)
                self._locks[x].remove(into)
        self._locks[source] = channels
        for other in self._locks:
            if source not in self._locks[other]:
                self._locks[other].append(source)
