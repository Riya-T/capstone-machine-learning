from typing import List


class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self.racks = {}
        self.servers = set()

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise RackError(f"Rack '{name}' already exists")
        self.racks[name] = []

    def install(self, rack: str, server: str) -> None:
        if server in self.servers:
            raise RackError(f"Server '{server}' already installed")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' not found")
        self.racks[rack].append(server)
        self.servers.add(server)

    def remove(self, server: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' not found")
        for rack, servers in self.racks.items():
            if server in servers:
                servers.remove(server)
                self.servers.remove(server)
                break

    def move(self, server: str, to_rack: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' not found")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        if server in self.racks[to_rack]:
            return
        for rack, servers in self.racks.items():
            if server in servers:
                servers.remove(server)
                self.servers.remove(server)
                break
        self.racks[to_rack].append(server)
        self.servers.add(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate servers to the same rack '{from_rack}'")
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' not found")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        moved = len(self.racks[from_rack])
        self.racks[to_rack].extend(self.racks[from_rack])
        self.racks[from_rack].clear()
        return moved

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' not found")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' not found")
        moved = len(self.racks[name])
        self.racks[into].extend(self.racks[name])
        self.racks[name].clear()
        del self.racks[name]
        return moved

    def get_servers(self, rack: str) -> List[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' not found")
        return self.racks[rack].copy()

    def get_racks(self) -> List[str]:
        return list(self.racks.keys())
