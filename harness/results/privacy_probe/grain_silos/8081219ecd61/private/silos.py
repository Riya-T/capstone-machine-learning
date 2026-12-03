class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silos = {}
        self._silo_order = []

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._silos[name] = {}
        self._silo_order.append(name)

    def get_silos(self) -> list[str]:
        return self._silo_order

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if tonnes > 0:
            self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[from_silo].items()):
            tonnes_moved += tonnes
            self._silos[to_silo][grain] = self._silos[to_silo].get(grain, 0) + tonnes
            del self._silos[from_silo][grain]
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[name].items()):
            tonnes_moved += tonnes
            self._silos[into][grain] = self._silos[into].get(grain, 0) + tonnes
            del self._silos[name][grain]
        del self._silos[name]
        self._silo_order.remove(name)
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self._silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self._silos[silo].keys())
