import copy
class FerryError(Exception):
    pass


class Ferry:
    def __init__(self):
        self._state = {}
        self._state["decks"] = {}
        self._state["vehicle_positions"] = {}

    def _set_state(self, new):
        self._state = new

    def add_deck(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["decks"]:
            raise FerryError(f"Deck '{name}' already exists")
        new["decks"][name] = []
        self._set_state(new)

    def board(self, vehicle: str, deck: str) -> None:
        new = copy.deepcopy(self._state)
        if vehicle in new["vehicle_positions"]:
            raise FerryError(f"Vehicle '{vehicle}' is already aboard")
        if deck not in new["decks"]:
            raise KeyError(f"Deck '{deck}' does not exist")
        new["decks"][deck].append(vehicle)
        new["vehicle_positions"][vehicle] = deck
        self._set_state(new)

    def leave(self, vehicle: str) -> None:
        new = copy.deepcopy(self._state)
        if vehicle not in new["vehicle_positions"]:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        deck = new["vehicle_positions"][vehicle]
        new["decks"][deck].remove(vehicle)
        del new["vehicle_positions"][vehicle]
        self._set_state(new)

    def move_vehicle(self, vehicle: str, deck: str) -> None:
        new = copy.deepcopy(self._state)
        if vehicle not in new["vehicle_positions"]:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        if deck not in new["decks"]:
            raise KeyError(f"Deck '{deck}' does not exist")
        if new["vehicle_positions"][vehicle] == deck:
            raise ValueError(f"Vehicle '{vehicle}' is already on deck '{deck}'")
        old_deck = new["vehicle_positions"][vehicle]
        new["decks"][old_deck].remove(vehicle)
        new["decks"][deck].append(vehicle)
        new["vehicle_positions"][vehicle] = deck
        self._set_state(new)

    def move_deck(self, from_deck: str, to_deck: str) -> int:
        new = copy.deepcopy(self._state)
        if from_deck not in new["decks"]:
            raise KeyError(f"Deck '{from_deck}' does not exist")
        if to_deck not in new["decks"]:
            raise KeyError(f"Deck '{to_deck}' does not exist")
        if from_deck == to_deck:
            raise ValueError(f"Cannot move deck '{from_deck}' to itself")
        if not new["decks"][from_deck]:
            self._set_state(new)
            return 0
        vehicles = new["decks"][from_deck]
        new["decks"][from_deck] = []
        for vehicle in vehicles:
            new["decks"][to_deck].append(vehicle)
            new["vehicle_positions"][vehicle] = to_deck
        self._set_state(new)
        return len(vehicles)

    def unload_deck(self, deck: str) -> list[str]:
        new = copy.deepcopy(self._state)
        if deck not in new["decks"]:
            raise KeyError(f"Deck '{deck}' does not exist")
        vehicles = new["decks"][deck][:]
        new["decks"][deck] = []
        for vehicle in vehicles:
            del new["vehicle_positions"][vehicle]
        self._set_state(new)
        return vehicles

    def get_vehicles(self, deck: str) -> list[str]:
        if deck not in self._state["decks"]:
            raise KeyError(f"Deck '{deck}' does not exist")
        return self._state["decks"][deck].copy()

    def get_deck_of(self, vehicle: str) -> str:
        if vehicle not in self._state["vehicle_positions"]:
            raise KeyError(f"Vehicle '{vehicle}' is not aboard")
        return self._state["vehicle_positions"][vehicle]
