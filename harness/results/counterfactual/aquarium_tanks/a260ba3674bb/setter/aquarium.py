import copy
class AquariumError(Exception):
    """Base exception for aquarium-related errors."""
    pass


class NotEnoughFish(AquariumError):
    """Exception raised when trying to remove more fish than available."""
    pass


class Aquarium:
    def __init__(self):
        self._state = {}
        self._state["tanks"] = {}

    def _set_state(self, new):
        self._state = new

    def add_tank(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["tanks"]:
            raise AquariumError(f"Tank '{name}' already exists.")
        new["tanks"][name] = {}
        self._set_state(new)

    def add_fish(self, tank: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if tank not in new["tanks"]:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species in new["tanks"][tank]:
            new["tanks"][tank][species] += count
        else:
            new["tanks"][tank][species] = count
        self._set_state(new)

    def remove_fish(self, tank: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if tank not in new["tanks"]:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species not in new["tanks"][tank] or new["tanks"][tank][species] < count:
            raise NotEnoughFish(f"Not enough {species} in tank '{tank}'.")
        new["tanks"][tank][species] -= count
        if new["tanks"][tank][species] == 0:
            del new["tanks"][tank][species]
        self._set_state(new)

    def move_all(self, from_tank: str, to_tank: str) -> int:
        new = copy.deepcopy(self._state)
        if from_tank == to_tank:
            raise ValueError("Cannot move fish to the same tank.")
        if from_tank not in new["tanks"] or to_tank not in new["tanks"]:
            raise KeyError(f"One or both tanks do not exist.")
        moved_count = sum(new["tanks"][from_tank].values())
        for species, count in new["tanks"][from_tank].items():
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_tank not in new["tanks"]:
                raise KeyError(f"Tank '{to_tank}' does not exist.")
            if species in new["tanks"][to_tank]:
                new["tanks"][to_tank][species] += count
            else:
                new["tanks"][to_tank][species] = count
        new["tanks"][from_tank].clear()
        self._set_state(new)
        return moved_count

    def drain_tank(self, from_tank: str, to_tank: str) -> int:
        new = copy.deepcopy(self._state)
        if from_tank == to_tank:
            raise ValueError("Cannot move fish to the same tank.")
        if from_tank not in new["tanks"]:
            raise KeyError(f"Tank '{from_tank}' does not exist.")
        if from_tank == to_tank:
            raise ValueError('Cannot move fish to the same tank.')
        if from_tank not in new["tanks"] or to_tank not in new["tanks"]:
            raise KeyError(f'One or both tanks do not exist.')
        moved_count = sum(new["tanks"][from_tank].values())
        for species, count in new["tanks"][from_tank].items():
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_tank not in new["tanks"]:
                raise KeyError(f"Tank '{to_tank}' does not exist.")
            if species in new["tanks"][to_tank]:
                new["tanks"][to_tank][species] += count
            else:
                new["tanks"][to_tank][species] = count
        new["tanks"][from_tank].clear()
        moved_count = moved_count
        del new["tanks"][from_tank]
        self._set_state(new)
        return moved_count

    def get_count(self, tank: str, species: str) -> int:
        if tank not in self._state["tanks"]:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return self._state["tanks"][tank].get(species, 0)

    def get_species(self, tank: str) -> list[str]:
        if tank not in self._state["tanks"]:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return sorted(self._state["tanks"][tank].keys())

    def get_tanks(self) -> list[str]:
        return list(self._state["tanks"].keys())
