from typing import List


class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = set()

    def add_rack(self, name: str) -> None:
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._racks[name] = []

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' already installed")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' not found")
        self._racks[rack].append(server)
        self._servers.add(server)

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' not found")
        for rack, servers in self._racks.items():
            if server in servers:
                servers.remove(server)
                self._servers.remove(server)
                break

    def move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' not found")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        if server in self._racks[to_rack]:
            return
        for rack, servers in self._racks.items():
            if server in servers:
                servers.remove(server)
                self._servers.remove(server)
                break
        self._racks[to_rack].append(server)
        self._servers.add(server)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate servers to the same rack '{from_rack}'")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' not found")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' not found")
        moved = len(self._racks[from_rack])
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
        self._racks[into].extend(self._racks[name])
        self._racks[name].clear()
        del self._racks[name]
        return moved

    def get_servers(self, rack: str) -> List[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' not found")
        return self._racks[rack].copy()

    def get_racks(self) -> List[str]:
        return list(self._racks.keys())
