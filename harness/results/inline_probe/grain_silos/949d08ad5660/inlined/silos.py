import copy


class SiloError(Exception):
    """Base class for silo-related errors."""
    pass


class NotEnoughGrain(SiloError):
    """Raised when trying to unload more grain than is available."""
    pass


class Silos:
    def __init__(self):
        self._silos = {}

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._silos[name] = {}

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot load non-positive tonnes of grain")
        if grain not in self._silos[silo]:
            self._silos[silo][grain] = 0
        self._silos[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot unload non-positive tonnes of grain")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos ({from_silo}, {to_silo}) do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = sum(self._silos[from_silo].values())
        for grain, tonnes in copy.copy(self._silos[from_silo]).items():
            if from_silo not in self._silos:
                raise KeyError(f"Silo '{from_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Cannot unload non-positive tonnes of grain')
            if grain not in self._silos[from_silo] or self._silos[from_silo][grain] < tonnes:
                raise NotEnoughGrain(f"Not enough {grain} in silo '{from_silo}'")
            self._silos[from_silo][grain] -= tonnes
            if self._silos[from_silo][grain] == 0:
                del self._silos[from_silo][grain]
            if to_silo not in self._silos:
                raise KeyError(f"Silo '{to_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Cannot load non-positive tonnes of grain')
            if grain not in self._silos[to_silo]:
                self._silos[to_silo][grain] = 0
            self._silos[to_silo][grain] += tonnes
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos ({name}, {into}) do not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = sum(self._silos[name].values())
        for grain, tonnes in copy.copy(self._silos[name]).items():
            if name not in self._silos:
                raise KeyError(f"Silo '{name}' does not exist")
            if tonnes <= 0:
                raise ValueError('Cannot unload non-positive tonnes of grain')
            if grain not in self._silos[name] or self._silos[name][grain] < tonnes:
                raise NotEnoughGrain(f"Not enough {grain} in silo '{name}'")
            self._silos[name][grain] -= tonnes
            if self._silos[name][grain] == 0:
                del self._silos[name][grain]
            if into not in self._silos:
                raise KeyError(f"Silo '{into}' does not exist")
            if tonnes <= 0:
                raise ValueError('Cannot load non-positive tonnes of grain')
            if grain not in self._silos[into]:
                self._silos[into][grain] = 0
            self._silos[into][grain] += tonnes
        del self._silos[name]
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self._silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(grain for grain in self._silos[silo] if self._silos[silo][grain] > 0)

    def get_silos(self) -> list[str]:
        return list(self._silos.keys())
