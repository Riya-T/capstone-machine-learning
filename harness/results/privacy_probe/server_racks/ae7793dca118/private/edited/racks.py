class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self._racks = {}
        self._servers = {}
        self._history = []

    def add_rack(self, name):
        if name in self._racks:
            raise RackError(f"Rack '{name}' already exists")
        self._record_state()
        self._racks[name] = []

    def get_racks(self):
        return list(self._racks.keys())

    def install(self, rack, server):
        if server in self._servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self._record_state()
        self._servers[server] = rack
        self._racks[rack].append(server)

    def remove(self, server):
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        self._record_state()
        rack = self._servers.pop(server)
        self._racks[rack].remove(server)

    def move(self, server, to_rack):
        if server not in self._servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if server == to_rack:
            return
        self._record_state()
        from_rack = self._servers[server]
        self._servers[server] = to_rack
        self._racks[from_rack].remove(server)
        self._racks[to_rack].append(server)

    def migrate_all(self, from_rack, to_rack):
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate to the same rack: {from_rack}")
        if from_rack not in self._racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self._racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        self._record_state()
        moved_servers = self._racks[from_rack]
        for server in moved_servers:
            self._servers[server] = to_rack
        self._racks[to_rack].extend(moved_servers)
        self._racks[from_rack] = []
        return len(moved_servers)

    def decommission_rack(self, name, into):
        if name == into:
            raise ValueError(f"Cannot decommission to the same rack: {name}")
        if name not in self._racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self._racks:
            raise KeyError(f"Rack '{into}' does not exist")
        self._record_state()
        servers = self._racks[name]
        for server in servers:
            self._servers[server] = into
        self._racks[into].extend(servers)
        del self._racks[name]
        return len(servers)

    def get_servers(self, rack):
        if rack not in self._racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return list(self._racks[rack])

    def undo(self):
        if not self._history:
            raise RackError("Nothing to undo")
        state = self._history.pop()
        self._racks = state['racks']
        self._servers = state['servers']

    def _record_state(self):
        self._history.append({
            'racks': {k: v[:] for k, v in self._racks.items()},
            'servers': self._servers.copy()
        })
