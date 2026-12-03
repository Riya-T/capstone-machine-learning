from typing import List, Tuple, Any, Callable

class RackError(Exception):
    pass

class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = set()
        self._history = []

    def _record_operation(self, func: Callable, *args: Any, **kwargs: Any) -> None:
        # Record the operation and its arguments
        self._history.append((func, args, kwargs))

    def undo(self) -> None:
        if not self._history:
            raise RackError("Nothing to undo")
        func, args, kwargs = self._history.pop()
        # Reverse the operation
        if func == self.add_rack:
            self.remove_rack(*args)
        elif func == self.install:
            self.remove(*args)
        elif func == self.remove:
            self.install(*args[0], args[1])
        elif func == self.move:
            self.move(*args[1], args[0])
        elif func == self.migrate_all:
            self.migrate_all(*args[1], args[0])
        elif func == self.decommission_rack:
            self.recommission_rack(*args[1], args[0])
        else:
            raise RackError("Undo not supported for this operation")

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._record_operation(self.add_rack, name)
        self._racks[name] = []

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' already installed")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' not found")
        self._record_operation(self.install, rack, server)
        self._racks[rack].append(server)
        self._servers.add(server)

    def remove(self, server: str, rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' not found")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' not found")
        if server not in self._racks[rack]:
            raise KeyError(f"Server '{server}' not in rack '{rack}'")
        index = self._racks[rack].index(server)
        self._record_operation(self.remove, server, rack)
        self._racks[rack].pop(index)
        self._servers.remove(server)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' not found")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        if server in self._racks[to_rack]:
            return
        for rack, servers in self._racks.items():
            if server in servers:
                index = servers.index(server)
                self._record_operation(self.move, server, to_rack)
                servers.pop(index)
                break
        self._racks[to_rack].append(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate servers to the same rack '{from_rack}'")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' not found")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        moved = len(self._racks[from_rack])
        self._record_operation(self.migrate_all, from_rack, to_rack)
        self._racks[to_rack].extend(self._racks[from_rack])
        self._racks[from_rack].clear()
        return moved

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' not found")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' not found")
        moved = len(self._racks[name])
        self._record_operation(self.decommission_rack, name, into)
        self._racks[into].extend(self._racks[name])
        self._racks[name].clear()
        del self._racks[name]
        return moved

    def recommmission_rack(self, name: str, from_rack: str) -> None:
        # Helper method to reverse decommission_rack
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._racks[name] = self._racks[from_rack]
        del self._racks[from_rack]

    def get_servers(self, rack: str) -> List[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' not found")
        return self._racks[rack].copy()

    def get_racks(self) -> List[str]:
        return list(self._racks.keys())

    def remove_rack(self, name: str) -> None:
        # Helper method to reverse add_rack
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' not found")
        del self._racks[name]
