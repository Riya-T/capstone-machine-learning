import copy
class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self._state = {}
        self._state["tables"] = {}
        self._state["guests"] = {}

    def _set_state(self, new):
        self._state = new

    def add_table(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["tables"]:
            raise SeatingError(f"Table '{name}' already exists")
        new["tables"][name] = []
        self._set_state(new)

    def seat(self, guest: str, table: str) -> None:
        new = copy.deepcopy(self._state)
        if guest in new["guests"]:
            raise SeatingError(f"Guest '{guest}' is already seated")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        new["tables"][table].append(guest)
        new["guests"][guest] = table
        self._set_state(new)

    def unseat(self, guest: str) -> None:
        new = copy.deepcopy(self._state)
        if guest not in new["guests"]:
            raise KeyError(f"Guest '{guest}' is not seated")
        table = new["guests"][guest]
        new["tables"][table].remove(guest)
        del new["guests"][guest]
        self._set_state(new)

    def move_guest(self, guest: str, table: str) -> None:
        new = copy.deepcopy(self._state)
        if guest not in new["guests"]:
            raise KeyError(f"Guest '{guest}' is not seated")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        if new["guests"][guest] == table:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'")
        if guest not in new["guests"]:
            raise KeyError(f"Guest '{guest}' is not seated")
        table_unseat = new["guests"][guest]
        new["tables"][table_unseat].remove(guest)
        del new["guests"][guest]
        if guest in new["guests"]:
            raise SeatingError(f"Guest '{guest}' is already seated")
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        new["tables"][table].append(guest)
        new["guests"][guest] = table
        self._set_state(new)

    def merge_tables(self, table: str, into_table: str) -> int:
        new = copy.deepcopy(self._state)
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        if into_table not in new["tables"]:
            raise KeyError(f"Table '{into_table}' does not exist")
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself")
        moved_guests = new["tables"][table]
        new["tables"][into_table].extend(moved_guests)
        for guest in moved_guests:
            new["guests"][guest] = into_table
        del new["tables"][table]
        self._set_state(new)
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        new = copy.deepcopy(self._state)
        if table not in new["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        guests = new["tables"][table]
        del new["tables"][table]
        for guest in guests:
            del new["guests"][guest]
        self._set_state(new)
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self._state["tables"]:
            raise KeyError(f"Table '{table}' does not exist")
        return self._state["tables"][table].copy()

    def get_tables(self) -> list[str]:
        return list(self._state["tables"].keys())
