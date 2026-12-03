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
        self._history.append(('add_rack', name, self._racks.copy()))
        self._racks[name] = []

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._history.append(('install', rack, server, self._racks.copy()))
        self._racks[rack].append(server)
        self._servers[server] = rack

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self._servers.pop(server)
        self._history.append(('remove', server, rack, self._racks.copy()))
        self._racks[rack].remove(server)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        from_rack = self._servers.pop(server)
        self._history.append(('move', server, from_rack, to_rack, self._racks.copy()))
        self._servers[server] = to_rack
        self._racks[from_rack].remove(server)
        self._racks[to_rack].append(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate to the same rack '{from_rack}'")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        servers = self._racks[from_rack].copy()
        self._history.append(('migrate_all', from_rack, to_rack, servers, self._racks.copy()))
        self._racks[from_rack] = []
        for server in servers:
            self._servers[server] = to_rack
            self._racks[to_rack].append(server)
        return len(servers)

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        servers = self._racks[name].copy()
        self._history.append(('decommission_rack', name, into, servers, self._racks.copy()))
        self._racks[name] = []
        for server in servers:
            self._servers[server] = into
            self._racks[into].append(server)
        del self._racks[name]
        return len(servers)

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return list(self._racks[rack])

    def undo(self) -> None:
        if not self._history:
            raise RackError("Nothing to undo")
        operation, *args = self._history.pop()
        if operation == 'add_rack':
            name, racks_before = args
            del self._racks[name]
            self._racks = racks_before
        elif operation == 'install':
            rack, server, racks_before = args
            self._racks[rack].remove(server)
            del self._servers[server]
            self._racks = racks_before
        elif operation == 'remove':
            server, rack, racks_before = args
            self._racks[rack].append(server)
            self._servers[server] = rack
            self._racks = racks_before
        elif operation == 'move':
            server, from_rack, to_rack, racks_before = args
            self._racks[to_rack].remove(server)
            self._racks[from_rack].append(server)
            self._servers[server] = from_rack
            self._racks = racks_before
        elif operation == 'migrate_all':
            from_rack, to_rack, servers, racks_before = args
            self._racks[to_rack] = [server for server in self._racks[to_rack] if server not in servers]
            self._racks[from_rack] = servers
            for server in servers:
                self._servers[server] = from_rack
            self._racks = racks_before
        elif operation == 'decommission_rack':
            name, into, servers, racks_before = args
            self._racks[name] = servers
            for server in servers:
                self._servers[server] = name
            self._racks[into] = [server for server in self._racks[into] if server not in servers]
            self._racks = racks_before
