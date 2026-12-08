class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self._tables = {}
        self._guests = {}

    def add_table(self, name: str) -> None:
        if name in self._tables:
            raise SeatingError(f"Table '{name}' already exists")
        self._tables[name] = []

    def seat(self, guest: str, table: str) -> None:
        if guest in self._guests:
            raise SeatingError(f"Guest '{guest}' is already seated")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        self._tables[table].append(guest)
        self._guests[guest] = table

    def unseat(self, guest: str) -> None:
        if guest not in self._guests:
            raise KeyError(f"Guest '{guest}' is not seated")
        table = self._guests[guest]
        self._tables[table].remove(guest)
        del self._guests[guest]

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in self._guests:
            raise KeyError(f"Guest '{guest}' is not seated")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        if self._guests[guest] == table:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'")
        if guest not in self._guests:
            raise KeyError(f"Guest '{guest}' is not seated")
        table_unseat = self._guests[guest]
        self._tables[table_unseat].remove(guest)
        del self._guests[guest]
        if guest in self._guests:
            raise SeatingError(f"Guest '{guest}' is already seated")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        self._tables[table].append(guest)
        self._guests[guest] = table

    def merge_tables(self, table: str, into_table: str) -> int:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        if into_table not in self._tables:
            raise KeyError(f"Table '{into_table}' does not exist")
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself")
        moved_guests = self._tables[table]
        self._tables[into_table].extend(moved_guests)
        for guest in moved_guests:
            self._guests[guest] = into_table
        del self._tables[table]
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        guests = self._tables[table]
        del self._tables[table]
        for guest in guests:
            del self._guests[guest]
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist")
        return self._tables[table].copy()

    def get_tables(self) -> list[str]:
        return list(self._tables.keys())
