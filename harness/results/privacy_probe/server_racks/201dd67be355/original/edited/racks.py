from typing import List, Tuple, Dict, Set, Any

class RackError(Exception):
    pass

class Racks:
    def __init__(self):
        self.racks: Dict[str, List[str]] = {}
        self.servers: Set[str] = set()
        self._history: List[Tuple[str, Any, Any, Any]] = []

    def _record_operation(self, method_name: str, *args, **kwargs, old_state=None):
        # Record the current state before the operation
        current_state = (self.racks.copy(), self.servers.copy())
        if old_state:
            self._history.append((method_name, args, old_state, current_state))
        else:
            self._history.append((method_name, args, current_state, None))

    def _undo_operation(self):
        if not self._history:
            raise RackError("Nothing to undo")
        method_name, args, old_state, _ = self._history.pop()
        # Restore the state to what it was before the operation
        self.racks, self.servers = old_state

    def add_rack(self, name: str) -> None:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('add_rack', name, old_state=current_state)
        if name in self.racks:
            raise RackError(f"Rack '{name}' already exists")
        self.racks[name] = []

    def install(self, rack: str, server: str) -> None:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('install', rack, server, old_state=current_state)
        if server in self.servers:
            raise RackError(f"Server '{server}' already installed")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' not found")
        self.racks[rack].append(server)
        self.servers.add(server)

    def remove(self, server: str) -> None:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('remove', server, old_state=current_state)
        if server not in self.servers:
            raise KeyError(f"Server '{server}' not found")
        for rack, servers in self.racks.items():
            if server in servers:
                servers.remove(server)
                self.servers.remove(server)
                break

    def move(self, server: str, to_rack: str) -> None:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('move', server, to_rack, old_state=current_state)
        if server not in self.servers:
            raise KeyError(f"Server '{server}' not found")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        if server in self.racks[to_rack]:
            return
        for rack, servers in self.racks.items():
            if server in servers:
                servers.remove(server)
                break
        self.racks[to_rack].append(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('migrate_all', from_rack, to_rack, old_state=current_state)
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate servers to the same rack '{from_rack}'")
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' not found")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        moved = len(self.racks[from_rack])
        servers_to_move = self.racks[from_rack].copy()
        self.racks[to_rack].extend(servers_to_move)
        self.racks[from_rack].clear()
        return moved

    def decommission_rack(self, name: str, into: str) -> int:
        current_state = (self.racks.copy(), self.servers.copy())
        self._record_operation('decommission_rack', name, into, old_state=current_state)
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' not found")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' not found")
        moved = len(self.racks[name])
        servers_to_move = self.racks[name].copy()
        self.racks[into].extend(servers_to_move)
        del self.racks[name]
        return moved

    def undo(self) -> None:
        self._undo_operation()

    def get_servers(self, rack: str) -> List[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' not found")
        return self.racks[rack].copy()

    def get_racks(self) -> List[str]:
        return list(self.racks.keys())
