class FerryError(Exception):
    pass


class Ferry:
    def __init__(self):
        self._decks = {}
        self._vehicle_positions = {}

    def add_deck(self, name: str) -> None:
        if name in self._decks:
            raise FerryError(f"Deck '{name}' already exists")
        self._decks[name] = []

    def board(self, vehicle: str, deck: str) -> None:
        if vehicle in self._vehicle_positions:
            raise FerryError(f"Vehicle '{vehicle}' is already aboard")
        if deck not in self._decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        self._decks[deck].append(vehicle)
        self._vehicle_positions[vehicle] = deck

    def leave(self, vehicle: str) -> None:
        if vehicle not in self._vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        deck = self._vehicle_positions[vehicle]
        self._decks[deck].remove(vehicle)
        del self._vehicle_positions[vehicle]

    def move_vehicle(self, vehicle: str, deck: str) -> None:
        if vehicle not in self._vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        if deck not in self._decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        if self._vehicle_positions[vehicle] == deck:
            raise ValueError(f"Vehicle '{vehicle}' is already on deck '{deck}'")
        from_deck = self._vehicle_positions[vehicle]
        self._decks[from_deck].remove(vehicle)
        self._decks[deck].append(vehicle)
        self._vehicle_positions[vehicle] = deck

    def move_deck(self, from_deck: str, to_deck: str) -> int:
        if from_deck not in self._decks:
            raise KeyError(f"Deck '{from_deck}' does not exist")
        if to_deck not in self._decks:
            raise KeyError(f"Deck '{to_deck}' does not exist")
        if from_deck == to_deck:
            raise ValueError(f"Cannot move deck '{from_deck}' to itself")
        moved_count = len(self._decks[from_deck])
        self._decks[to_deck].extend(self._decks[from_deck])
        self._decks[from_deck].clear()
        for vehicle in self._decks[to_deck]:
            self._vehicle_positions[vehicle] = to_deck
        return moved_count

    def unload_deck(self, deck: str) -> list[str]:
        if deck not in self._decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        vehicles = self._decks[deck][:]
        self._decks[deck].clear()
        for vehicle in vehicles:
            del self._vehicle_positions[vehicle]
        return vehicles

    def get_vehicles(self, deck: str) -> list[str]:
        if deck not in self._decks:
            raise KeyError(f"Deck '{deck}' does not exist")
        return self._decks[deck].copy()

    def get_deck_of(self, vehicle: str) -> str:
        if vehicle not in self._vehicle_positions:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        return self._vehicle_positions[vehicle]
