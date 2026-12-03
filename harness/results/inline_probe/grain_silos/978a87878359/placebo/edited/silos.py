import copy

class SiloError(Exception):
    pass

class NotEnoughGrain(SiloError):
    pass

class Silos:
    def __init__(self):
        self._silos = {}
        self._order = []
        self._history = []

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silos already exists: {name}")
        self._history.append(('add_silo', (name,), copy.deepcopy(self._state())))
        self._silos[name] = {}
        self._order.append(name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        self._load(silo, grain, tonnes)

    def _load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silos[silo]:
            self._silos[silo][grain] = 0
        self._silos[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        self._unload(silo, grain, tonnes)

    def _unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in {silo}")
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"Silo not found: {from_silo} or {to_silo}")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silos[from_silo]).items():
            self.unload(from_silo, grain, tonnes)
            self.load(to_silo, grain, tonnes)
            tonnes_moved += tonnes
        self._history.append(('blend_into', (from_silo, to_silo), copy.deepcopy(self._state())))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"Silo not found: {name} or {into}")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silos[name]).items():
            self.unload(name, grain, tonnes)
            self.load(into, grain, tonnes)
            tonnes_moved += tonnes
        del self._silos[name]
        self._order.remove(name)
        self._history.append(('demolish_silo', (name, into), copy.deepcopy(self._state())))
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        return self._silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        return sorted(grain for grain in self._silos[silo] if self._silos[silo][grain] > 0)

    def get_silos(self) -> list[str]:
        return self._order

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        method, args, state = self._history.pop()
        self._restore_state(state)
        if method == 'add_silo':
            self._undo_add_silo(args[0])
        elif method == 'load':
            self._undo_load(*args)
        elif method == 'unload':
            self._undo_unload(*args)
        elif method == 'blend_into':
            self._undo_blend_into(*args)
        elif method == 'demolish_silo':
            self._undo_demolish_silo(*args)

    def _undo_add_silo(self, name: str) -> None:
        if name in self._silos:
            del self._silos[name]
            self._order.remove(name)

    def _undo_load(self, silo: str, grain: str, tonnes: int) -> None:
        self.unload(silo, grain, tonnes)

    def _undo_unload(self, silo: str, grain: str, tonnes: int) -> None:
        self.load(silo, grain, tonnes)

    def _undo_blend_into(self, from_silo: str, to_silo: str) -> None:
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silos[to_silo]).items():
            self.unload(to_silo, grain, tonnes)
            self.load(from_silo, grain, tonnes)
            tonnes_moved += tonnes

    def _undo_demolish_silo(self, name: str, into: str) -> None:
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silos[into]).items():
            self.unload(into, grain, tonnes)
            self.load(name, grain, tonnes)
            tonnes_moved += tonnes
        self._silos[name] = {}
        self._order.append(name)

    def _state(self) -> dict:
        return {
            '_silos': copy.deepcopy(self._silos),
            '_order': copy.deepcopy(self._order),
            '_history': copy.deepcopy(self._history)
        }

    def _restore_state(self, state: dict) -> None:
        self._silos = state['_silos']
        self._order = state['_order']
        self._history = state['_history']
