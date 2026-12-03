import copy


class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = {}
        self._history = []

    def _record(self, action, *args, **kwargs):
        self._history.append((action, args, kwargs, copy.deepcopy(self._racks), copy.deepcopy(self._servers)))

    def _apply(self, action, *args, **kwargs):
        method = getattr(self, action)
        result = method(*args, **kwargs)
        return result

    def _undo(self):
        if not self._history:
            raise RackError("Nothing to undo")
        action, args, kwargs, racks, servers = self._history.pop()
        self._racks = racks
        self._servers = servers

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._record("add_rack", name)
        self._apply("add_rack", name)

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' already exists")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._record("install", rack, server)
        self._apply("install", rack, server)

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self._servers[server]
        self._record("remove", server)
        self._apply("remove", server)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if server == to_rack:
            return
        self._record("move", server, to_rack)
        self._apply("move", server, to_rack)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError("Cannot migrate to the same rack")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        moved = len(self._racks[from_rack])
        self._record("migrate_all", from_rack, to_rack)
        self._apply("migrate_all", from_rack, to_rack)
        return moved

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot decommission a rack into itself")
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        moved = len(self._racks[name])
        self._record("decommission_rack", name, into)
        self._apply("decommission_rack", name, into)
        return moved

    def undo(self) -> None:
        self._undo()

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return copy.deepcopy(self._racks[rack])

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())

    def _add_rack(self, name: str) -> None:
        self._racks[name] = []

    def _install(self, rack: str, server: str) -> None:
        self._racks[rack].append(server)
        self._servers[server] = rack

    def _remove(self, server: str) -> None:
        rack = self._servers[server]
        index = self._racks[rack].index(server)
        del self._racks[rack][index]
        del self._servers[server]

    def _move(self, server: str, to_rack: str) -> None:
        from_rack = self._servers[server]
        index = self._racks[from_rack].index(server)
        del self._racks[from_rack][index]
        self._racks[to_rack].append(server)
        self._servers[server] = to_rack

    def _migrate_all(self, from_rack: str, to_rack: str) -> int:
        servers = self._racks[from_rack].copy()
        self._racks[from_rack].clear()
        self._racks[to_rack].extend(servers)
        for server in servers:
            self._servers[server] = to_rack
        return len(servers)

    def _decommission_rack(self, name: str, into: str) -> int:
        servers = self._racks[name].copy()
        self._racks[name].clear()
        self._racks.pop(name)
        self._racks[into].extend(servers)
        for server in servers:
            self._servers[server] = into
        return len(servers)
