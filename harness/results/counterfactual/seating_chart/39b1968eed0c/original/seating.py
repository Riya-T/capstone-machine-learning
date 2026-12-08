class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self.tables = {}
        self.table_order = []

    def add_table(self, name: str) -> None:
        if name in self.tables:
            raise SeatingError(f"Table '{name}' already exists.")
        self.tables[name] = []
        self.table_order.append(name)

    def seat(self, guest: str, table: str) -> None:
        if guest in [g for table_guests in self.tables.values() for g in table_guests]:
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        self.tables[table].append(guest)

    def unseat(self, guest: str) -> None:
        for table, guests in self.tables.items():
            if guest in guests:
                guests.remove(guest)
                return
        raise KeyError(f"Guest '{guest}' is not seated.")

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in [g for table_guests in self.tables.values() for g in table_guests]:
            raise KeyError(f"Guest '{guest}' is not seated.")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if guest in self.tables[table]:
            raise ValueError(f"Guest '{guest}' is already seated at table '{table}'.")
        self.unseat(guest)
        self.seat(guest, table)

    def merge_tables(self, table: str, into_table: str) -> int:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if into_table not in self.tables:
            raise KeyError(f"Table '{into_table}' does not exist.")
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' with itself.")
        moved_guests = len(self.tables[table])
        self.tables[into_table].extend(self.tables[table])
        del self.tables[table]
        self.table_order.remove(table)
        return moved_guests

    def clear_table(self, table: str) -> int:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        guests = len(self.tables[table])
        del self.tables[table]
        self.table_order.remove(table)
        return guests

    def get_guests(self, table: str) -> list[str]:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        return self.tables[table]

    def get_tables(self) -> list[str]:
        return self.table_order
