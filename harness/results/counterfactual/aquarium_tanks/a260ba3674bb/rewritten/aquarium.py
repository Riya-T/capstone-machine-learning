class AquariumError(Exception):
    """Base exception for aquarium-related errors."""
    pass


class NotEnoughFish(AquariumError):
    """Exception raised when trying to remove more fish than available."""
    pass


class Aquarium:
    def __init__(self):
        self._tanks = {}

    def add_tank(self, name: str) -> None:
        if name in self._tanks:
            raise AquariumError(f"Tank '{name}' already exists.")
        self._tanks[name] = {}

    def add_fish(self, tank: str, species: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if tank not in self._tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species in self._tanks[tank]:
            self._tanks[tank][species] += count
        else:
            self._tanks[tank][species] = count

    def remove_fish(self, tank: str, species: str, count: int) -> None:
        if tank not in self._tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species not in self._tanks[tank] or self._tanks[tank][species] < count:
            raise NotEnoughFish(f"Not enough {species} in tank '{tank}'.")
        self._tanks[tank][species] -= count
        if self._tanks[tank][species] == 0:
            del self._tanks[tank][species]

    def move_all(self, from_tank: str, to_tank: str) -> int:
        if from_tank == to_tank:
            raise ValueError("Cannot move fish to the same tank.")
        if from_tank not in self._tanks or to_tank not in self._tanks:
            raise KeyError(f"One or both tanks do not exist.")
        moved_count = sum(self._tanks[from_tank].values())
        for species, count in self._tanks[from_tank].items():
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_tank not in self._tanks:
                raise KeyError(f"Tank '{to_tank}' does not exist.")
            if species in self._tanks[to_tank]:
                self._tanks[to_tank][species] += count
            else:
                self._tanks[to_tank][species] = count
        self._tanks[from_tank].clear()
        return moved_count

    def drain_tank(self, from_tank: str, to_tank: str) -> int:
        if from_tank == to_tank:
            raise ValueError("Cannot move fish to the same tank.")
        if from_tank not in self._tanks:
            raise KeyError(f"Tank '{from_tank}' does not exist.")
        if from_tank == to_tank:
            raise ValueError('Cannot move fish to the same tank.')
        if from_tank not in self._tanks or to_tank not in self._tanks:
            raise KeyError(f'One or both tanks do not exist.')
        moved_count = sum(self._tanks[from_tank].values())
        for species, count in self._tanks[from_tank].items():
            if count <= 0:
                raise ValueError('Count must be greater than 0.')
            if to_tank not in self._tanks:
                raise KeyError(f"Tank '{to_tank}' does not exist.")
            if species in self._tanks[to_tank]:
                self._tanks[to_tank][species] += count
            else:
                self._tanks[to_tank][species] = count
        self._tanks[from_tank].clear()
        moved_count = moved_count
        del self._tanks[from_tank]
        return moved_count

    def get_count(self, tank: str, species: str) -> int:
        if tank not in self._tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return self._tanks[tank].get(species, 0)

    def get_species(self, tank: str) -> list[str]:
        if tank not in self._tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return sorted(self._tanks[tank].keys())

    def get_tanks(self) -> list[str]:
        return list(self._tanks.keys())
