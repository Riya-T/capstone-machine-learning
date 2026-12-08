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
        if guest in [g for table_guests in self._tables.values() for g in table_guests]:
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        self._tables[table].append(guest)

    def unseat(self, guest: str) -> None:
        for table, guests in self._tables.items():
            if guest in guests:
                guests.remove(guest)
                return
        raise KeyError(f"Guest '{guest}' is not seated.")

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in [g for table_guests in self._tables.values() for g in table_guests]:
            raise KeyError(f"Guest '{guest}' is not seated.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if guest in self._tables[table]:
            raise ValueError(f"Guest '{guest}' is already seated at table '{table}'.")
        self.unseat(guest)
        if guest in [g_seat for table_guests_seat in self._tables.values() for g_seat in table_guests_seat]:
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        self._tables[table].append(guest)

    def merge_tables(self, table: str, into_table: str) -> int:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if into_table not in self._tables:
            raise KeyError(f"Table '{into_table}' does not exist.")
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' with itself.")
        moved_guests = len(self._tables[table])
        self._tables[into_table].extend(self._tables[table])
        del self._tables[table]
        self._table_order.remove(table)
        return moved_guests

    def clear_table(self, table: str) -> int:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        guests = len(self._tables[table])
        del self._tables[table]
        self._table_order.remove(table)
        return guests

    def get_guests(self, table: str) -> list[str]:
        if table not in self._tables:
            raise KeyError(f"Table '{table}' does not exist.")
        return self._tables[table]

    def get_tables(self) -> list[str]:
        return self._table_order
