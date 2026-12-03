class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self.racks = {}
        self.servers = {}

    def add_rack(self, name):
        if name in self.racks:
            raise RackError(f"Rack '{name}' already exists")
        self.racks[name] = []

    def get_racks(self):
        return list(self.racks.keys())

    def install(self, rack, server):
        if server in self.servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self.servers[server] = rack
        self.racks[rack].append(server)

    def remove(self, server):
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self.servers.pop(server)
        self.racks[rack].remove(server)

    def move(self, server, to_rack):
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if server == to_rack:
            return
        from_rack = self.servers[server]
        self.servers[server] = to_rack
        self.racks[from_rack].remove(server)
        self.racks[to_rack].append(server)

    def migrate_all(self, from_rack, to_rack):
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate to the same rack: {from_rack}")
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        moved_servers = self.racks[from_rack]
        for server in moved_servers:
            self.servers[server] = to_rack
        self.racks[to_rack].extend(moved_servers)
        self.racks[from_rack] = []
        return len(moved_servers)

    def decommission_rack(self, name, into):
        if name == into:
            raise ValueError(f"Cannot decommission to the same rack: {name}")
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' does not exist")
        servers = self.racks[name]
        for server in servers:
            self.servers[server] = into
        self.racks[into].extend(servers)
        self.racks[name] = []
        del self.racks[name]
        return len(servers)

    def get_servers(self, rack):
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return list(self.racks[rack])
