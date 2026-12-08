import copy
class GardenError(Exception): ...

class NotEnoughPlants(GardenError): ...

class Garden:
    def __init__(self):
        self._state = {}
        self._state["beds"] = {}
        self._state["bed_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_bed(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["beds"]:
            raise GardenError(f"Bed '{name}' already exists")
        new["beds"][name] = {}
        new["bed_order"].append(name)
        self._set_state(new)

    def plant(self, bed: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if bed not in new["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if species not in new["beds"][bed]:
            new["beds"][bed][species] = 0
        new["beds"][bed][species] += count
        self._set_state(new)

    def pull(self, bed: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if bed not in new["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in new["beds"][bed] or new["beds"][bed][species] < count:
            raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{bed}'")
        new["beds"][bed][species] -= count
        if new["beds"][bed][species] == 0:
            del new["beds"][bed][species]
        self._set_state(new)

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        new = copy.deepcopy(self._state)
        if from_bed not in new["beds"] or to_bed not in new["beds"]:
            raise KeyError(f"Bed '{from_bed}' or '{to_bed}' does not exist")
        if from_bed == to_bed:
            raise ValueError(f"Cannot transplant from and to the same bed '{from_bed}'")
        total_transplanted = 0
        for species, count in list(new["beds"][from_bed].items()):
            if from_bed not in new["beds"]:
                raise KeyError(f"Bed '{from_bed}' does not exist")
            if species not in new["beds"][from_bed] or new["beds"][from_bed][species] < count:
                raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{from_bed}'")
            new["beds"][from_bed][species] -= count
            if new["beds"][from_bed][species] == 0:
                del new["beds"][from_bed][species]
            if to_bed not in new["beds"]:
                raise KeyError(f"Bed '{to_bed}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if species not in new["beds"][to_bed]:
                new["beds"][to_bed][species] = 0
            new["beds"][to_bed][species] += count
            total_transplanted += count
        self._set_state(new)
        return total_transplanted

    def clear_bed(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["beds"] or into not in new["beds"]:
            raise KeyError(f"Bed '{name}' or '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot clear and move to the same bed '{name}'")
        total_transplanted = 0
        for species, count in list(new["beds"][name].items()):
            if name not in new["beds"]:
                raise KeyError(f"Bed '{name}' does not exist")
            if species not in new["beds"][name] or new["beds"][name][species] < count:
                raise NotEnoughPlants(f"Not enough plants of '{species}' in bed '{name}'")
            new["beds"][name][species] -= count
            if new["beds"][name][species] == 0:
                del new["beds"][name][species]
            if into not in new["beds"]:
                raise KeyError(f"Bed '{into}' does not exist")
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if species not in new["beds"][into]:
                new["beds"][into][species] = 0
            new["beds"][into][species] += count
            total_transplanted += count
        del new["beds"][name]
        new["bed_order"].remove(name)
        self._set_state(new)
        return total_transplanted

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self._state["beds"][bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self._state["beds"][bed].keys())

    def get_beds(self) -> list[str]:
        return self._state["bed_order"]
