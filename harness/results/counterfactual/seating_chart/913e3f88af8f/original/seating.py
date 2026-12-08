class SeatingError(Exception):
    pass


class SeatingChart:
    def __init__(self):
        self.tables = {}
        self.guests = {}

    def add_table(self, name: str) -> None:
        if name in self.tables:
            raise SeatingError(f"Table '{name}' already exists")
        self.tables[name] = []

    def seat(self, guest: str, table: str) -> None:
        if guest in self.guests:
            raise SeatingError(f"Guest '{guest}' is already seated")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist")
        self.tables[table].append(guest)
        self.guests[guest] = table

    def unseat(self, guest: str) -> None:
        if guest not in self.guests:
            raise KeyError(f"Guest '{guest}' is not seated")
        table = self.guests[guest]
        self.tables[table].remove(guest)
        del self.guests[guest]

    def move_guest(self, guest: str, table: str) -> None:
        if guest not in self.guests:
            raise KeyError(f"Guest '{guest}' is not seated")
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist")
        if self.guests[guest] == table:
            raise ValueError(f"Guest '{guest}' is already at table '{table}'")
        self.unseat(guest)
        self.seat(guest, table)

    def merge_tables(self, table: str, into_table: str) -> int:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist")
        if into_table not in self.tables:
            raise KeyError(f"Table '{into_table}' does not exist")
        if table == into_table:
            raise ValueError(f"Cannot merge table '{table}' into itself")
        moved_guests = self.tables[table]
        self.tables[into_table].extend(moved_guests)
        for guest in moved_guests:
            self.guests[guest] = into_table
        del self.tables[table]
        return len(moved_guests)

    def clear_table(self, table: str) -> int:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist")
        guests = self.tables[table]
        del self.tables[table]
        for guest in guests:
            del self.guests[guest]
        return len(guests)

    def get_guests(self, table: str) -> list[str]:
        if table not in self.tables:
            raise KeyError(f"Table '{table}' does not exist")
        return self.tables[table].copy()

    def get_tables(self) -> list[str]:
        return list(self.tables.keys())
