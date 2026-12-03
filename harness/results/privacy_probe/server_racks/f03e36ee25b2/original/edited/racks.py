class RackError(Exception):
    pass


class Racks:
    def __init__(self):
        self.racks = {}
        self.servers = {}
        self.undo_stack = []

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise RackError(f"Rack '{name}' already exists")
        self.racks[name] = []
        self._record_operation('add_rack', name=name)

    def get_racks(self) -> list[str]:
        return list(self.racks.keys())

    def install(self, rack: str, server: str) -> None:
        if server in self.servers:
            raise RackError(f"Server '{server}' is already installed")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        self.racks[rack].append(server)
        self.servers[server] = rack
        self._record_operation('install', server=server, rack=rack)

    def remove(self, server: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        rack = self.servers.pop(server)
        self.racks[rack].remove(server)
        self._record_operation('remove', server=server, rack=rack)

    def move(self, server: str, to_rack: str) -> None:
        if server not in self.servers:
            raise KeyError(f"Server '{server}' is not installed")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        from_rack = self.servers.pop(server)
        self.servers[server] = to_rack
        self.racks[from_rack].remove(server)
        self.racks[to_rack].append(server)
        self._record_operation('move', server=server, from_rack=from_rack, to_rack=to_rack)

    def migrate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError(f"Cannot migrate to the same rack '{from_rack}'")
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        servers = self.racks[from_rack].copy()
        self.racks[from_rack] = []
        for server in servers:
            self.servers[server] = to_rack
            self.racks[to_rack].append(server)
        self._record_operation('migrate_all', from_rack=from_rack, to_rack=to_rack, servers=servers, original_from_rack_order=servers)
        return len(servers)

    def decommission_rack(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError(f"Cannot decommission rack '{name}' into itself")
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' does not exist")
        servers = self.racks[name].copy()
        self.racks[name] = []
        for server in servers:
            self.servers[server] = into
            self.racks[into].append(server)
        del self.racks[name]
        self._record_operation('decommission_rack', name=name, into=into, servers=servers)
        return len(servers)

    def get_servers(self, rack: str) -> list[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return list(self.racks[rack])

    def undo(self) -> None:
        if not self.undo_stack:
            raise RackError("Nothing to undo")
        operation = self.undo_stack.pop()
        self._undo_operation(operation)

    def _record_operation(self, action: str, **kwargs) -> None:
        self.undo_stack.append({'action': action, **kwargs})

    def _undo_operation(self, operation: dict) -> None:
        if operation['action'] == 'add_rack':
            del self.racks[operation['name']]
        elif operation['action'] == 'install':
            self.racks[operation['rack']].remove(operation['server'])
            del self.servers[operation['server']]
        elif operation['action'] == 'remove':
            self.racks[operation['rack']].append(operation['server'])
            self.servers[operation['server']] = operation['rack']
        elif operation['action'] == 'move':
            from_rack = operation['from_rack']
            to_rack = operation['to_rack']
            server = operation['server']
            self.racks[to_rack].remove(server)
            self.racks[from_rack].append(server)
            self.servers[server] = from_rack
        elif operation['action'] == 'migrate_all':
            from_rack = operation['from_rack']
            to_rack = operation['to_rack']
            servers = operation['servers']
            original_from_rack_order = operation['original_from_rack_order']
            for server in servers:
                self.racks[to_rack].remove(server)
                self.racks[from_rack].append(server)
                self.servers[server] = from_rack
            # Restore the original order in the from_rack
            self.racks[from_rack] = original_from_rack_order
        elif operation['action'] == 'decommission_rack':
            name = operation['name']
            into = operation['into']
            servers = operation['servers']
            for server in servers:
                self.racks[into].remove(server)
                self.racks[name].append(server)
                self.servers[server] = name
            self.racks[name] = servers
