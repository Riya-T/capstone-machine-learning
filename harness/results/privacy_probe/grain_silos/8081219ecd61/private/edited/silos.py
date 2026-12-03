class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silos = {}
        self._silo_order = []
        self._history = []  # Stack to keep track of operations

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        before_state = self._clone_state()
        self._silos[name] = {}
        self._silo_order.append(name)
        self._history.append(('add_silo', before_state, (name,)))

    def get_silos(self) -> list[str]:
        return self._silo_order

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        before_state = self._clone_state()
        if tonnes > 0:
            self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes
        self._history.append(('load', before_state, (silo, grain, tonnes)))

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        before_state = self._clone_state()
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]
        self._history.append(('unload', before_state, (silo, grain, tonnes)))

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        before_state = self._clone_state()
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[from_silo].items()):
            tonnes_moved += tonnes
            self._silos[to_silo][grain] = self._silos[to_silo].get(grain, 0) + tonnes
            del self._silos[from_silo][grain]
        self._history.append(('blend_into', before_state, (from_silo, to_silo, tonnes_moved)))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        before_state = self._clone_state()
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[name].items()):
            tonnes_moved += tonnes
            self._silos[into][grain] = self._silos[into].get(grain, 0) + tonnes
            del self._silos[name][grain]
        del self._silos[name]
        self._silo_order.remove(name)
        self._history.append(('demolish_silo', before_state, (name, into, tonnes_moved)))
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self._silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self._silos[silo].keys())

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        operation, before_state, args = self._history.pop()
        self._restore_state(before_state)

    def _clone_state(self):
        return {
            '_silos': {k: v.copy() for k, v in self._silos.items()},
            '_silo_order': self._silo_order.copy()
        }

    def _restore_state(self, state):
        self._silos = {k: v.copy() for k, v in state['_silos'].items()}
        self._silo_order = state['_silo_order'].copy()
