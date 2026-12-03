import copy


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

    def install(self, rack: str, server: str) -> None:
        if server in self._servers:
            raise RackError(f"Server '{server}' already exists")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._racks[rack].append(server)
        self._servers[server] = rack

    def remove(self, server: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self._servers[server]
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
        self._racks[rack].remove(server)
        self._racks[to_rack].append(server)
        self._servers[server] = to_rack

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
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
        if name == into:
            raise ValueError('Cannot migrate to the same rack')
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        moved = len(self._racks[name])
        self._racks[into].extend(self._racks[name])
        self._racks[name].clear()
        for server in self._racks[into]:
            self._servers[server] = into
        moved = moved
        del self._racks[name]
        return moved

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return copy.deepcopy(self._racks[rack])

    def get_racks(self) -> list[str]:
        return list(self._racks.keys())
