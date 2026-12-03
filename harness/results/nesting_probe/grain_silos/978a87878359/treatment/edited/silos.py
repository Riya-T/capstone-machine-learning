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
        self._record_change("add_silo", name)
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
        self._record_change("_load", silo, grain, tonnes)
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
        self._record_change("_unload", silo, grain, tonnes)
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"Silo not found: {from_silo} or {to_silo}")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        tonnes_moved = 0
        silo_copy = copy.copy(self._silos)
        for grain, tonnes in copy.copy(silo_copy[from_silo]).items():
            self._unload(from_silo, grain, tonnes)
            self._load(to_silo, grain, tonnes)
            tonnes_moved += tonnes
        self._record_change("blend_into", from_silo, to_silo, tonnes_moved, silo_copy)
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"Silo not found: {name} or {into}")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        tonnes_moved = 0
        silo_copy = copy.copy(self._silos)
        for grain, tonnes in copy.copy(silo_copy[name]).items():
            self._unload(name, grain, tonnes)
            self._load(into, grain, tonnes)
            tonnes_moved += tonnes
        del self._silos[name]
        self._order.remove(name)
        self._record_change("demolish_silo", name, into, tonnes_moved, silo_copy)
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
        change = self._history.pop()
        method, *args, silo_state = change
        if method == "add_silo":
            self._undo_add_silo(*args)
        elif method == "_load":
            self._undo_load(*args)
        elif method == "_unload":
            self._undo_unload(*args)
        elif method == "blend_into":
            self._undo_blend_into(*args, silo_state)
        elif method == "demolish_silo":
            self._undo_demolish_silo(*args, silo_state)

    def _record_change(self, method, *args, silo_state=None):
        if silo_state is None:
            silo_state = copy.deepcopy(self._silos)
        self._history.append((method, *args, silo_state))

    def _undo_add_silo(self, name):
        del self._silos[name]
        self._order.remove(name)

    def _undo_load(self, silo, grain, tonnes):
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def _undo_unload(self, silo, grain, tonnes):
        self._silos[silo][grain] += tonnes

    def _undo_blend_into(self, from_silo, to_silo, tonnes_moved, silo_state):
        self._silos = copy.deepcopy(silo_state)
        for grain, tonnes in copy.copy(silo_state[from_silo]).items():
            self._load(from_silo, grain, tonnes)
            self._unload(to_silo, grain, tonnes)

    def _undo_demolish_silo(self, name, into, tonnes_moved, silo_state):
        self._silos[name] = silo_state[name]
        self._order.append(name)
        for grain, tonnes in copy.copy(silo_state[name]).items():
            self._load(name, grain, tonnes)
            self._unload(into, grain, tonnes)
        self._silos = copy.deepcopy(silo_state)
