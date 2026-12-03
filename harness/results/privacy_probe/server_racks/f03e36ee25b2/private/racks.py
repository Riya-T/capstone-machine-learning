class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = {}

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._racks[name] = []

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._racks[rack].append(server)
        self._servers[server] = rack

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self._servers.pop(server)
        self._racks[rack].remove(server)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        from_rack = self._servers.pop(server)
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
        servers = self._racks[from_rack]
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
        servers = self._racks[name]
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
