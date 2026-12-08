class FerryError(Exception):
    pass


class Ferry:
    def __init__(self):
        self.decks = {}
        self.vehicle_positions = {}

    def add_deck(self, name: str) -> None:
        if name in self.decks:
            raise FerryError(f"Deck '{name}' already exists")
        self.decks[name] = []

    def board(self, vehicle: str, deck: str) -> None:
        if vehicle in self.vehicle_positions:
            raise FerryError(f"Vehicle '{vehicle}' is already aboard")
        if deck not in self.decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        self.decks[deck].append(vehicle)
        self.vehicle_positions[vehicle] = deck

    def leave(self, vehicle: str) -> None:
        if vehicle not in self.vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        deck = self.vehicle_positions[vehicle]
        self.decks[deck].remove(vehicle)
        del self.vehicle_positions[vehicle]

    def move_vehicle(self, vehicle: str, deck: str) -> None:
        if vehicle not in self.vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        if deck not in self.decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        if self.vehicle_positions[vehicle] == deck:
            raise ValueError(f"Vehicle '{vehicle}' is already on deck '{deck}'")
        from_deck = self.vehicle_positions[vehicle]
        self.decks[from_deck].remove(vehicle)
        self.decks[deck].append(vehicle)
        self.vehicle_positions[vehicle] = deck

    def move_deck(self, from_deck: str, to_deck: str) -> int:
        if from_deck not in self.decks:
            raise KeyError(f"Deck '{from_deck}' does not exist")
        if to_deck not in self.decks:
            raise KeyError(f"Deck '{to_deck}' does not exist")
        if from_deck == to_deck:
            raise ValueError(f"Cannot move deck '{from_deck}' to itself")
        moved_count = len(self.decks[from_deck])
        self.decks[to_deck].extend(self.decks[from_deck])
        self.decks[from_deck].clear()
        for vehicle in self.decks[to_deck]:
            self.vehicle_positions[vehicle] = to_deck
        return moved_count

    def unload_deck(self, deck: str) -> list[str]:
        if deck not in self.decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        vehicles = self.decks[deck][:]
        self.decks[deck].clear()
        for vehicle in vehicles:
            del self.vehicle_positions[vehicle]
        return vehicles

    def get_vehicles(self, deck: str) -> list[str]:
        if deck not in self.decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        return self.decks[deck].copy()

    def get_deck_of(self, vehicle: str) -> str:
        if vehicle not in self.vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        return self.vehicle_positions[vehicle]
