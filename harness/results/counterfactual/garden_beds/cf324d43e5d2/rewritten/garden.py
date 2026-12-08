class GardenError(Exception): ...

class NotEnoughPlants(GardenError): ...

class Garden:
    def __init__(self):
        self._beds = {}
        self._bed_order = []

    def add_bed(self, name: str) -> None:
        if name in self._beds:
            raise GardenError(f"Bed '{name}' already exists")
        self._beds[name] = {}
        self._bed_order.append(name)

    def plant(self, bed: str, species: str, count: int) -> None:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if species not in self._beds[bed]:
            self._beds[bed][species] = 0
        self._beds[bed][species] += count

    def pull(self, bed: str, species: str, count: int) -> None:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in self._beds[bed] or self._beds[bed][species] < count:
            raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{bed}'")
        self._beds[bed][species] -= count
        if self._beds[bed][species] == 0:
            del self._beds[bed][species]

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        if from_bed not in self._beds or to_bed not in self._beds:
            raise KeyError(f"Bed '{from_bed}' or '{to_bed}' does not exist")
        if from_bed == to_bed:
            raise ValueError(f"Cannot transplant from and to the same bed '{from_bed}'")
        total_transplanted = 0
        for species, count in list(self._beds[from_bed].items()):
            if from_bed not in self._beds:
                raise KeyError(f"Bed '{from_bed}' does not exist")
            if species not in self._beds[from_bed] or self._beds[from_bed][species] < count:
                raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{from_bed}'")
            self._beds[from_bed][species] -= count
            if self._beds[from_bed][species] == 0:
                del self._beds[from_bed][species]
            if to_bed not in self._beds:
                raise KeyError(f"Bed '{to_bed}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if species not in self._beds[to_bed]:
                self._beds[to_bed][species] = 0
            self._beds[to_bed][species] += count
            total_transplanted += count
        return total_transplanted

    def clear_bed(self, name: str, into: str) -> int:
        if name not in self._beds or into not in self._beds:
            raise KeyError(f"Bed '{name}' or '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot clear and move to the same bed '{name}'")
        total_transplanted = 0
        for species, count in list(self._beds[name].items()):
            if name not in self._beds:
                raise KeyError(f"Bed '{name}' does not exist")
            if species not in self._beds[name] or self._beds[name][species] < count:
                raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{name}'")
            self._beds[name][species] -= count
            if self._beds[name][species] == 0:
                del self._beds[name][species]
            if into not in self._beds:
                raise KeyError(f"Bed '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if species not in self._beds[into]:
                self._beds[into][species] = 0
            self._beds[into][species] += count
            total_transplanted += count
        del self._beds[name]
        self._bed_order.remove(name)
        return total_transplanted

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self._beds[bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self._beds:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self._beds[bed].keys())

    def get_beds(self) -> list[str]:
        return self._bed_order
