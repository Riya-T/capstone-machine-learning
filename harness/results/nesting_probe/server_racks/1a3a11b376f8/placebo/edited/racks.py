import copy


class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = {}
        self._history = []

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._history.append(('add_rack', name, None, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        self._racks[name] = []

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' already exists")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._history.append(('install', rack, server, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        self._racks[rack].append(server)
        self._servers[server] = rack

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self._servers[server]
        self._history.append(('remove', rack, server, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        self._racks[rack].remove(server)
        del self._servers[server]

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if server == to_rack:
            return
        rack = self._servers[server]
        self._history.append(('move', rack, server, to_rack, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        self._racks[rack].remove(server)
        self._racks[to_rack].append(server)
        self._servers[server] = to_rack

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        moved = self._migrate_all(from_rack, to_rack)
        self._history.append(('migrate_all', from_rack, to_rack, moved, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        return moved

    def _migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError("Cannot migrate to the same rack")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        moved = len(self._racks[from_rack])
        self._racks[to_rack].extend(self._racks[from_rack])
        self._racks[from_rack].clear()
        for server in self._racks[to_rack]:
            self._servers[server] = to_rack
        return moved

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot decommission a rack into itself")
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        moved = self.migrate_all(name, into)
        self._history.append(('decommission_rack', name, into, moved, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))
        del self._racks[name]
        return moved

    def undo(self) -> None:
        if not self._history:
            raise RackError("Nothing to undo")
        action, *args = self._history.pop()
        getattr(self, f'_undo_{action}')(*args)

    def _undo_add_rack(self, name: str, _, __, ___) -> None:
        del self._racks[name]

    def _undo_install(self, rack: str, server: str, _, __) -> None:
        self._racks[rack].remove(server)
        del self._servers[server]

    def _undo_remove(self, rack: str, server: str, _, __) -> None:
        self._racks[rack].append(server)
        self._servers[server] = rack

    def _undo_move(self, from_rack: str, server: str, to_rack: str, _, __) -> None:
        self._racks[to_rack].remove(server)
        self._racks[from_rack].append(server)
        self._servers[server] = from_rack

    def _undo_migrate_all(self, from_rack: str, to_rack: str, moved: int, _, __) -> None:
        for _ in range(moved):
            server = self._racks[to_rack].pop()
            self._racks[from_rack].insert(0, server)
            self._servers[server] = from_rack

    def _undo_decommission_rack(self, name: str, into: str, moved: int, _, __) -> None:
        self.add_rack(name)
        for _ in range(moved):
            server = self._racks[into].pop()
            self._racks[name].insert(0, server)
            self._servers[server] = name

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return copy.deepcopy(self._racks[rack])

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())
