class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self.racks = {}
        self.servers = {}

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise RackError(f"Rack '{name}' already exists")
        self.racks[name] = []

    def get_racks(self) -> list[str]:
        return list(self.racks.keys())

    def install(self, rack: str, server: str) -> None:
        if server in self.servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self.racks[rack].append(server)
        self.servers[server] = rack

    def remove(self, server: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self.servers.pop(server)
        self.racks[rack].remove(server)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        from_rack = self.servers.pop(server)
        self.servers[server] = to_rack
        self.racks[from_rack].remove(server)
        self.racks[to_rack].append(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate to the same rack '{from_rack}'")
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        servers = self.racks[from_rack]
        self.racks[from_rack] = []
        for server in servers:
            self.servers[server] = to_rack
            self.racks[to_rack].append(server)
        return len(servers)

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' does not exist")
        servers = self.racks[name]
        self.racks[name] = []
        for server in servers:
            self.servers[server] = into
            self.racks[into].append(server)
        del self.racks[name]
        return len(servers)

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return list(self.racks[rack])
