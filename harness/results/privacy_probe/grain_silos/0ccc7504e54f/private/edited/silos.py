class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silos = {}
        self._silo_order = []
        self._operation_history = []

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._record_operation('add_silo', name)
        self._silos[name] = {}
        self._silo_order.append(name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        self._record_operation('load', silo, grain, tonnes)
        self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._record_operation('unload', silo, grain, tonnes)
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        silo_state = (self._silos[from_silo].copy(), self._silos[to_silo].copy())
        self._record_operation('blend_into', from_silo, to_silo, silo_state)
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[from_silo].items()):
            self._silos[to_silo][grain] = self._silos[to_silo].get(grain, 0) + tonnes
            tonnes_moved += tonnes
            del self._silos[from_silo][grain]
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        silo_state = (self._silos[name].copy(), self._silos[into].copy())
        self._record_operation('demolish_silo', name, into, silo_state)
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[name].items()):
            self._silos[into][grain] = self._silos[into].get(grain, 0) + tonnes
            tonnes_moved += tonnes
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

    def get_silos(self) -> list[str]:
        return self._silo_order

    def _record_operation(self, operation, *args):
        self._operation_history.append((operation, args))

    def undo(self) -> None:
        if not self._operation_history:
            raise SiloError("Nothing to undo")
        operation, args = self._operation_history.pop()
        if operation == 'add_silo':
            self._undo_add_silo(*args)
        elif operation == 'load':
            self._undo_load(*args)
        elif operation == 'unload':
            self._undo_unload(*args)
        elif operation == 'blend_into':
            self._undo_blend_into(*args)
        elif operation == 'demolish_silo':
            self._undo_demolish_silo(*args)

    def _undo_add_silo(self, name):
        del self._silos[name]
        self._silo_order.remove(name)

    def _undo_load(self, silo, grain, tonnes):
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def _undo_unload(self, silo, grain, tonnes):
        self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes

    def _undo_blend_into(self, from_silo, to_silo, silo_state):
        from_silo_state, to_silo_state = silo_state
        self._silos[from_silo] = from_silo_state
        self._silos[to_silo] = to_silo_state

    def _undo_demolish_silo(self, name, into, silo_state):
        name_state, into_state = silo_state
        self._silos[name] = name_state
        self._silos[into] = into_state
        self._silo_order.append(name)
