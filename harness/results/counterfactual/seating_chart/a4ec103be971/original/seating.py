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
        if guest in sum(self.tables.values(), []):
            raise SeatingError(f"Guest '{guest}' is already seated.")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        self.tables[table].append(guest)

    def unseat(self, guest: str) -> None:
        if guest not in sum(self.tables.values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        for table, guests in self.tables.items():
            if guest in guests:
                self.tables[table].remove(guest)
                return

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in sum(self.tables.values(), []):
            raise KeyError(f"Guest '{guest}' is not seated.")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if guest in self.tables[table]:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'.")
        for table_from, guests in self.tables.items():
            if guest in guests:
                self.tables[table_from].remove(guest)
                self.tables[table].append(guest)
                return

    def merge_tables(self, table: str, into_table: str) -> int:
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself.")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        if into_table not in self.tables:
            raise KeyError(f"Table '{into_table}' does not exist.")
        moved_guests = self.tables.pop(table)
        self.tables[into_table].extend(moved_guests)
        self.table_order.remove(table)
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        guests = self.tables.pop(table)
        self.table_order.remove(table)
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist.")
        return self.tables[table].copy()

    def get_tables(self) -> list[str]:
        return self.table_order.copy()
