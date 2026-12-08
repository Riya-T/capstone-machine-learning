class GardenError(Exception): ...

class NotEnoughPlants(GardenError): ...

class Garden:
    def __init__(self):
        self.beds = {}
        self.bed_order = []

    def add_bed(self, name: str) -> None:
        if name in self.beds:
            raise GardenError(f"Bed '{name}' already exists")
        self.beds[name] = {}
        self.bed_order.append(name)

    def plant(self, bed: str, species: str, count: int) -> None:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if species not in self.beds[bed]:
            self.beds[bed][species] = 0
        self.beds[bed][species] += count

    def pull(self, bed: str, species: str, count: int) -> None:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self.beds[bed] or self.beds[bed][species] < count:
            raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{bed}'")
        self.beds[bed][species] -= count
        if self.beds[bed][species] == 0:
            del self.beds[bed][species]

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        if from_bed not in self.beds or to_bed not in self.beds:
            raise KeyError(f"Bed '{from_bed}' or '{to_bed}' does not exist")
        if from_bed == to_bed:
            raise ValueError(f"Cannot transplant from and to the same bed '{from_bed}'")
        total_transplanted = 0
        for species, count in list(self.beds[from_bed].items()):
            self.pull(from_bed, species, count)
            self.plant(to_bed, species, count)
            total_transplanted += count
        return total_transplanted

    def clear_bed(self, name: str, into: str) -> int:
        if name not in self.beds or into not in self.beds:
            raise KeyError(f"Bed '{name}' or '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot clear and move to the same bed '{name}'")
        total_transplanted = 0
        for species, count in list(self.beds[name].items()):
            self.pull(name, species, count)
            self.plant(into, species, count)
            total_transplanted += count
        del self.beds[name]
        self.bed_order.remove(name)
        return total_transplanted

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self.beds[bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self.beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self.beds[bed].keys())

    def get_beds(self) -> list[str]:
        return self.bed_order
