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
            raise NotEnoughPlants(f"No {species} in bed '{bed}'")
        if new["beds"][bed][species] < count:
            raise NotEnoughPlants(f"Not enough {species} in bed '{bed}'")
        new["beds"][bed][species] -= count
        if new["beds"][bed][species] == 0:
            del new["beds"][bed][species]
        self._set_state(new)

    def transplant_all(self, from_bed: str, to_bed: str) -> int:
        new = copy.deepcopy(self._state)
        if from_bed == to_bed:
            raise ValueError("Cannot transplant to the same bed")
        if from_bed not in new["beds"]:
            raise KeyError(f"Bed '{from_bed}' does not exist")
        if to_bed not in new["beds"]:
            raise KeyError(f"Bed '{to_bed}' does not exist")
        count = sum(new["beds"][from_bed].values())
        for species, num in new["beds"][from_bed].items():
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if to_bed not in new["beds"]:
                raise KeyError(f"Bed '{to_bed}' does not exist")
            if species not in new["beds"][to_bed]:
                new["beds"][to_bed][species] = 0
            new["beds"][to_bed][species] += num
        new["beds"][from_bed].clear()
        self._set_state(new)
        return count

    def clear_bed(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name == into:
            raise ValueError("Cannot clear and move to the same bed")
        if name not in new["beds"]:
            raise KeyError(f"Bed '{name}' does not exist")
        if into not in new["beds"]:
            raise KeyError(f"Bed '{into}' does not exist")
        count = sum(new["beds"][name].values())
        for species, num in new["beds"][name].items():
            if num <= 0:
                raise ValueError('Count must be greater than 0')
            if into not in new["beds"]:
                raise KeyError(f"Bed '{into}' does not exist")
            if species not in new["beds"][into]:
                new["beds"][into][species] = 0
            new["beds"][into][species] += num
        del new["beds"][name]
        self._set_state(new)
        return count

    def get_count(self, bed: str, species: str) -> int:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return self._state["beds"][bed].get(species, 0)

    def get_species(self, bed: str) -> list[str]:
        if bed not in self._state["beds"]:
            raise KeyError(f"Bed '{bed}' does not exist")
        return sorted(self._state["beds"][bed].keys())

    def get_beds(self) -> list[str]:
        return list(self._state["beds"].keys())
