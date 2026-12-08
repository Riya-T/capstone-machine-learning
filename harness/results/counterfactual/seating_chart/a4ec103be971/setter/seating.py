import copy
class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self._state = {}
        self._state["tables"] = {}
        self._state["table_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_table(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["tables"]:
            raise SeatingError(f"Table '{name}' already exists.")
        new["tables"][name] = []
        new["table_order"].append(name)
        self._set_state(new)

    def seat(self, guest: str, table: str) -> None:
        new = copy.deepcopy(self._state)
        if guest in sum(new["tables"].values(), []):
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist.")
        new["tables"][table].append(guest)
        self._set_state(new)

    def unseat(self, guest: str) -> None:
        new = copy.deepcopy(self._state)
        if guest not in sum(new["tables"].values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        for table, guests in new["tables"].items():
            if guest in guests:
                new["tables"][table].remove(guest)
                self._set_state(new)
                return
        self._set_state(new)

    def move_guest(self, guest: str, table: str) -> None:
        new = copy.deepcopy(self._state)
        if guest not in sum(new["tables"].values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist.")
        if guest in new["tables"][table]:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'.")
        for table_from, guests in new["tables"].items():
            if guest in guests:
                new["tables"][table_from].remove(guest)
                new["tables"][table].append(guest)
                self._set_state(new)
                return
        self._set_state(new)

    def merge_tables(self, table: str, into_table: str) -> int:
        new = copy.deepcopy(self._state)
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself.")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist.")
        if into_table not in new["tables"]:
            raise KeyError(f"Table '{into_table}' does not exist.")
        moved_guests = new["tables"].pop(table)
        new["tables"][into_table].extend(moved_guests)
        new["table_order"].remove(table)
        self._set_state(new)
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        new = copy.deepcopy(self._state)
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist.")
        guests = new["tables"].pop(table)
        new["table_order"].remove(table)
        self._set_state(new)
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self._state["tables"]:
            raise KeyError(f"Table '{table}' does not exist.")
        return self._state["tables"][table].copy()

    def get_tables(self) -> list[str]:
        return self._state["table_order"].copy()
