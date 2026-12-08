class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self._tables = {}
        self._table_order = []

    def add_table(self, name: str) -> None:
        if name in self._tables:
            raise SeatingError(f"Table '{name}' already exists.")
        self._tables[name] = []
        self._table_order.append(name)

    def seat(self, guest: str, table: str) -> None:
        if guest in sum(self._tables.values(), []):
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        self._tables[table].append(guest)

    def unseat(self, guest: str) -> None:
        if guest not in sum(self._tables.values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        for table, guests in self._tables.items():
            if guest in guests:
                self._tables[table].remove(guest)
                return

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in sum(self._tables.values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if guest in self._tables[table]:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'.")
        for table_from, guests in self._tables.items():
            if guest in guests:
                self._tables[table_from].remove(guest)
                self._tables[table].append(guest)
                return

    def merge_tables(self, table: str, into_table: str) -> int:
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if into_table not in self._tables:
            raise KeyError(f"Table '{into_table}' does not exist.")
        moved_guests = self._tables.pop(table)
        self._tables[into_table].extend(moved_guests)
        self._table_order.remove(table)
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        guests = self._tables.pop(table)
        self._table_order.remove(table)
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        return self._tables[table].copy()

    def get_tables(self) -> list[str]:
        return self._table_order.copy()
