class AquariumError(Exception):
    pass


class NotEnoughFish(AquariumError):
    pass


class Aquarium:
    def __init__(self):
        self.tanks = {}

    def add_tank(self, name: str) -> None:
        if name in self.tanks:
            raise AquariumError(f"Tank '{name}' already exists.")
        self.tanks[name] = {}

    def add_fish(self, tank: str, species: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if tank not in self.tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species not in self.tanks[tank]:
            self.tanks[tank][species] = 0
        self.tanks[tank][species] += count

    def remove_fish(self, tank: str, species: str, count: int) -> None:
        if tank not in self.tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        if species not in self.tanks[tank]:
            raise NotEnoughFish(f"No fish of species '{species}' in tank '{tank}'.")
        if self.tanks[tank][species] < count:
            raise NotEnoughFish(f"Not enough fish of species '{species}' in tank '{tank}'.")
        self.tanks[tank][species] -= count
        if self.tanks[tank][species] == 0:
            del self.tanks[tank][species]

    def move_all(self, from_tank: str, to_tank: str) -> int:
        if from_tank == to_tank:
            raise ValueError("Cannot move fish to the same tank.")
        if from_tank not in self.tanks:
            raise KeyError(f"Tank '{from_tank}' does not exist.")
        if to_tank not in self.tanks:
            raise KeyError(f"Tank '{to_tank}' does not exist.")
        moved_count = sum(self.tanks[from_tank].values())
        for species, count in self.tanks[from_tank].items():
            self.tanks[to_tank][species] = count
        self.tanks[from_tank].clear()
        return moved_count

    def drain_tank(self, from_tank: str, to_tank: str) -> int:
        if from_tank == to_tank:
            raise ValueError("Cannot drain fish into the same tank.")
        if from_tank not in self.tanks:
            raise KeyError(f"Tank '{from_tank}' does not exist.")
        if to_tank not in self.tanks:
            raise KeyError(f"Tank '{to_tank}' does not exist.")
        moved_count = sum(self.tanks[from_tank].values())
        for species, count in self.tanks[from_tank].items():
            self.tanks[to_tank][species] = count
        del self.tanks[from_tank]
        return moved_count

    def get_count(self, tank: str, species: str) -> int:
        if tank not in self.tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return self.tanks[tank].get(species, 0)

    def get_species(self, tank: str) -> list[str]:
        if tank not in self.tanks:
            raise KeyError(f"Tank '{tank}' does not exist.")
        return sorted(self.tanks[tank].keys())

    def get_tanks(self) -> list[str]:
        return list(self.tanks.keys())
