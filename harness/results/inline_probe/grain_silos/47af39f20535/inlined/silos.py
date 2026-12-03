import copy


class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silo_names = []
        self._silo_grains = {}

    def add_silo(self, name: str) -> None:
        if name in self._silo_names:
            raise SiloError(f"Silo '{name}' already exists")
        self._silo_names.append(name)
        self._silo_grains[name] = {}

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._silo_grains[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            raise NotEnoughGrain(f"Silo '{silo}' does not have {grain}")
        if self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Silo '{silo}' does not have enough {grain}")
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' does not exist")
        if to_silo not in self._silo_names:
            raise KeyError(f"Silo '{to_silo}' does not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = 0
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            if from_silo not in self._silo_names:
                raise KeyError(f"Silo '{from_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[from_silo]:
                raise NotEnoughGrain(f"Silo '{from_silo}' does not have {grain}")
            if self._silo_grains[from_silo][grain] < tonnes:
                raise NotEnoughGrain(f"Silo '{from_silo}' does not have enough {grain}")
            self._silo_grains[from_silo][grain] -= tonnes
            if self._silo_grains[from_silo][grain] == 0:
                del self._silo_grains[from_silo][grain]
            if to_silo not in self._silo_names:
                raise KeyError(f"Silo '{to_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[to_silo]:
                self._silo_grains[to_silo][grain] = 0
            self._silo_grains[to_silo][grain] += tonnes
            tonnes_moved += tonnes
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silo_names:
            raise KeyError(f"Silo '{name}' does not exist")
        if into not in self._silo_names:
            raise KeyError(f"Silo '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = 0
        for grain, tonnes in copy.deepcopy(self._silo_grains[name]).items():
            if name not in self._silo_names:
                raise KeyError(f"Silo '{name}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[name]:
                raise NotEnoughGrain(f"Silo '{name}' does not have {grain}")
            if self._silo_grains[name][grain] < tonnes:
                raise NotEnoughGrain(f"Silo '{name}' does not have enough {grain}")
            self._silo_grains[name][grain] -= tonnes
            if self._silo_grains[name][grain] == 0:
                del self._silo_grains[name][grain]
            if into not in self._silo_names:
                raise KeyError(f"Silo '{into}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[into]:
                self._silo_grains[into][grain] = 0
            self._silo_grains[into][grain] += tonnes
            tonnes_moved += tonnes
        del self._silo_names[self._silo_names.index(name)]
        del self._silo_grains[name]
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if grain not in self._silo_grains[silo]:
            return 0
        return self._silo_grains[silo][grain]

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(grain for grain in self._silo_grains[silo] if self._silo_grains[silo][grain] > 0)

    def get_silos(self) -> list[str]:
        return self._silo_names
