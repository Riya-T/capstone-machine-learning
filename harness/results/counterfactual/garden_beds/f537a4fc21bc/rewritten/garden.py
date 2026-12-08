class GardenError(Exception):
    pass


class NotEnoughPlants(GardenError):
    pass


class Garden:
    def __init__(self):
        self._beds = {}

    def add_bed(self, name: str) -> None:
        if name in self._beds:
            raise GardenError(f"Bed '{name}' already exists")
        self._beds[name] = {}

    def plant(self, bed: str, species: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self._beds[bed]:
            self._beds[bed][species] = 0
        self._beds[bed][species] += count

    def pull(self, bed: str, species: str, count: int) -> None:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self._beds[bed]:
            raise NotEnoughPlants(f"No {species} in bed '{bed}'")
        if self._beds[bed][species] < count:
            raise NotEnoughPlants(f"Not enough {species} in bed '{bed}'")
        self._beds[bed][species] -= count
        if self._beds[bed][species] == 0:
            del self._beds[bed][species]

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        if from_bed == to_bed:
            raise ValueError("Cannot transplant to the same bed")
        if from_bed not in self._beds:
            raise KeyError(f"Bed '{from_bed}' does not exist")
        if to_bed not in self._beds:
            raise KeyError(f"Bed '{to_bed}' does not exist")
        count = sum(self._beds[from_bed].values())
        for species, num in self._beds[from_bed].items():
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if to_bed not in self._beds:
                raise KeyError(f"Bed '{to_bed}' does not exist")
            if species not in self._beds[to_bed]:
                self._beds[to_bed][species] = 0
            self._beds[to_bed][species] += num
        self._beds[from_bed].clear()
        return count

    def clear_bed(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot clear and move to the same bed")
        if name not in self._beds:
            raise KeyError(f"Bed '{name}' does not exist")
        if into not in self._beds:
            raise KeyError(f"Bed '{into}' does not exist")
        count = sum(self._beds[name].values())
        for species, num in self._beds[name].items():
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if into not in self._beds:
                raise KeyError(f"Bed '{into}' does not exist")
            if species not in self._beds[into]:
                self._beds[into][species] = 0
            self._beds[into][species] += num
        del self._beds[name]
        return count

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self._beds[bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self._beds[bed].keys())

    def get_beds(self) -> list[str]:
        return list(self._beds.keys())
