import copy
class GardenError(Exception):
    pass


class NotEnoughPlants(GardenError):
    pass


class Garden:
    def __init__(self):
        self._state = {}
        self._state["beds"] = {}

    def _set_state(self, new):
        self._state = new

    def add_bed(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["beds"]:
            raise GardenError(f"Bed '{name}' already exists")
        new["beds"][name] = {}
        self._set_state(new)

    def plant(self, bed: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if bed not in new["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in new["beds"][bed]:
            new["beds"][bed][species] = 0
        new["beds"][bed][species] += count
        self._set_state(new)

    def pull(self, bed: str, species: str, count: int) -> None:
        new = copy.deepcopy(self._state)
        if bed not in new["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        if species not in new["beds"][bed]:
            raise NotEnoughPlants(f"No plants of species '{species}' in bed '{bed}'")
        if new["beds"][bed][species] < count:
            raise NotEnoughPlants(f"Not enough plants of species '{species}' in bed '{bed}'")
        new["beds"][bed][species] -= count
        self._set_state(new)

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        new = copy.deepcopy(self._state)
        if from_bed not in new["beds"] or to_bed not in new["beds"]:
            raise KeyError(f"One or both beds '{from_bed}' and '{to_bed}' do not exist")
        if from_bed == to_bed:
            raise ValueError("Cannot transplant from and to the same bed")
        moved_count = 0
        for species, count in list(new["beds"][from_bed].items()):
            moved_count += count
            if from_bed not in new["beds"]:
                raise KeyError(f"Bed '{from_bed}' does not exist")
            if species not in new["beds"][from_bed]:
                raise NotEnoughPlants(f"No plants of species '{species}' in bed '{from_bed}'")
            if new["beds"][from_bed][species] < count:
                raise NotEnoughPlants(f"Not enough plants of species '{species}' in bed '{from_bed}'")
            new["beds"][from_bed][species] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if to_bed not in new["beds"]:
                raise KeyError(f"Bed '{to_bed}' does not exist")
            if species not in new["beds"][to_bed]:
                new["beds"][to_bed][species] = 0
            new["beds"][to_bed][species] += count
        self._set_state(new)
        return moved_count

    def clear_bed(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["beds"] or into not in new["beds"]:
            raise KeyError(f"One or both beds '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot clear and move to the same bed")
        moved_count = 0
        for species, count in list(new["beds"][name].items()):
            moved_count += count
            if name not in new["beds"]:
                raise KeyError(f"Bed '{name}' does not exist")
            if species not in new["beds"][name]:
                raise NotEnoughPlants(f"No plants of species '{species}' in bed '{name}'")
            if new["beds"][name][species] < count:
                raise NotEnoughPlants(f"Not enough plants of species '{species}' in bed '{name}'")
            new["beds"][name][species] -= count
            if count <= 0:
                raise ValueError('Count must be greater than 0')
            if into not in new["beds"]:
                raise KeyError(f"Bed '{into}' does not exist")
            if species not in new["beds"][into]:
                new["beds"][into][species] = 0
            new["beds"][into][species] += count
        del new["beds"][name]
        self._set_state(new)
        return moved_count

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self._state["beds"][bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(species for species in self._state["beds"][bed] if self._state["beds"][bed][species] > 0)

    def get_beds(self) -> list[str]:
        return list(self._state["beds"].keys())
