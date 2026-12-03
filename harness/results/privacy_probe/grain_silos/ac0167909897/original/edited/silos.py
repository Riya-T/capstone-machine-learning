import copy

class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self.silos = {}
        self.silo_order = []
        self.history = []

    def _record_state(self):
        # Record the current state of silos and silo_order
        self.history.append((copy.deepcopy(self.silos), copy.deepcopy(self.silo_order)))

    def add_silo(self, name: str) -> None:
        if name in self.silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._record_state()
        self.silos[name] = {}
        self.silo_order.append(name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        self._record_state()
        self.silos[silo][grain] = self.silos[silo].get(grain, 0) + tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self.silos[silo] or self.silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._record_state()
        self.silos[silo][grain] -= tonnes
        if self.silos[silo][grain] == 0:
            del self.silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self.silos or to_silo not in self.silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        self._record_state()
        tonnes_moved = 0
        for grain, tonnes in list(self.silos[from_silo].items()):
            self.silos[to_silo][grain] = self.silos[to_silo].get(grain, 0) + tonnes
            tonnes_moved += tonnes
            del self.silos[from_silo][grain]
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self.silos or into not in self.silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        self._record_state()
        tonnes_moved = 0
        for grain, tonnes in self.silos[name].items():
            self.silos[into][grain] = self.silos[into].get(grain, 0) + tonnes
            tonnes_moved += tonnes
        del self.silos[name]
        self.silo_order.remove(name)
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self.silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self.silos[silo].keys())

    def get_silos(self) -> list[str]:
        return self.silo_order

    def undo(self) -> None:
        if not self.history:
            raise SiloError("Nothing to undo")
        self.silos, self.silo_order = self.history.pop()
