class GardenError(Exception):
    pass


class NotEnoughPlants(GardenError):
    pass


class Garden:
    def __init__(self):
        self.beds = {}

    def add_bed(self, name: str) -> None:
        if name in self.beds:
            raise GardenError(f"Bed '{name}' already exists")
        self.beds[name] = {}

    def plant(self, bed: str, species: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self.beds[bed]:
            self.beds[bed][species] = 0
        self.beds[bed][species] += count

    def pull(self, bed: str, species: str, count: int) -> None:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self.beds[bed]:
            raise NotEnoughPlants(f"No {species} in bed '{bed}'")
        if self.beds[bed][species] < count:
            raise NotEnoughPlants(f"Not enough {species} in bed '{bed}'")
        self.beds[bed][species] -= count
        if self.beds[bed][species] == 0:
            del self.beds[bed][species]

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        if from_bed == to_bed:
            raise ValueError("Cannot transplant to the same bed")
        if from_bed not in self.beds:
            raise KeyError(f"Bed '{from_bed}' does not exist")
        if to_bed not in self.beds:
            raise KeyError(f"Bed '{to_bed}' does not exist")
        count = sum(self.beds[from_bed].values())
        for species, num in self.beds[from_bed].items():
            self.plant(to_bed, species, num)
        self.beds[from_bed].clear()
        return count

    def clear_bed(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot clear and move to the same bed")
        if name not in self.beds:
            raise KeyError(f"Bed '{name}' does not exist")
        if into not in self.beds:
            raise KeyError(f"Bed '{into}' does not exist")
        count = sum(self.beds[name].values())
        for species, num in self.beds[name].items():
            self.plant(into, species, num)
        del self.beds[name]
        return count

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self.beds[bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self.beds[bed].keys())

    def get_beds(self) -> list[str]:
        return list(self.beds.keys())
