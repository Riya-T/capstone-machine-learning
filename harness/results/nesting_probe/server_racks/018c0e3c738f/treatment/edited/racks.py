import copy


class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = {}
        self._history = []

    def _save_state(self):
        self._history.append((copy.deepcopy(self._racks), copy.deepcopy(self._servers)))

    def add_rack(self, name: str) -> None:
        self._save_state()
        if name in self._racks:
            raise RackError(f"Rack {name} already exists")
        self._racks[name] = []

    def install(self, rack: str, server: str) -> None:
        self._save_state()
        if server in self._servers:
            raise RackError(f"Server {server} already exists")
        if rack not in self._racks:
            raise KeyError(f"Rack {rack} does not exist")
        self._racks[rack].append(server)
        self._servers[server] = rack

    def remove(self, server: str) -> None:
        self._save_state()
        if server not in self._servers:
            raise KeyError(f"Server {server} is not installed")
        rack = self._servers[server]
        self._racks[rack].remove(server)
        del self._servers[server]

    def move(self, server: str, to_rack: str) -> None:
        self._save_state()
        self._move(server, to_rack)

    def _move(self, server: str, to_rack: str) -> None:
        if server not in self._servers:
            raise KeyError(f"Server {server} is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack {to_rack} does not exist")
        if server == to_rack:
            return
        rack = self._servers[server]
        self._racks[rack].remove(server)
        self._racks[to_rack].append(server)
        self._servers[server] = to_rack

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        self._save_state()
        if from_rack == to_rack:
            raise ValueError("Cannot migrate to the same rack")
        if from_rack not in self._racks:
            raise KeyError(f"Rack {from_rack} does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack {to_rack} does not exist")
        servers = self._racks[from_rack][:]
        for server in servers:
            self._move(server, to_rack)
        return len(servers)

    def decommission_rack(self, name: str, into: str) -> int:
        self._save_state()
        if name == into:
            raise ValueError("Cannot decommission to the same rack")
        if name not in self._racks:
            raise KeyError(f"Rack {name} does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack {into} does not exist")
        servers = self._racks[name][:]
        for server in servers:
            self._move(server, into)
        del self._racks[name]
        return len(servers)

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self._racks:
            raise KeyError(f"Rack {rack} does not exist")
        return copy.deepcopy(self._racks[rack])

    def get_racks(self) -> list[str]:
        return copy.deepcopy(list(self._racks.keys()))

    def undo(self) -> None:
        if not self._history:
            raise RackError("Nothing to undo")
        self._racks, self._servers = self._history.pop()
