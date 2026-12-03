import copy
from collections import deque

class SiloError(Exception):
    """Base class for silo-related errors."""
    pass


class NotEnoughGrain(SiloError):
    """Raised when trying to unload more grain than is available."""
    pass


class Silos:
    def __init__(self):
        self._silos = {}
        self._history = deque()

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._history.append(('add_silo', copy.deepcopy(self._silos), name))
        self._silos[name] = {}

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        self._load(silo, grain, tonnes)

    def _load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot load non-positive tonnes of grain")
        if grain not in self._silos[silo]:
            self._silos[silo][grain] = 0
        self._history.append(('load', copy.deepcopy(self._silos), silo, grain, self._silos[silo][grain]))
        self._silos[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        self._unload(silo, grain, tonnes)

    def _unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot unload non-positive tonnes of grain")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._history.append(('unload', copy.deepcopy(self._silos), silo, grain, self._silos[silo][grain]))
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos ({from_silo}, {to_silo}) do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = sum(self._silos[from_silo].values())
        from_silo_copy = copy.deepcopy(self._silos[from_silo])
        to_silo_copy = copy.deepcopy(self._silos[to_silo])
        for grain, tonnes in copy.copy(self._silos[from_silo]).items():
            self.unload(from_silo, grain, tonnes)
            self.load(to_silo, grain, tonnes)
        self._history.append(('blend_into', from_silo_copy, to_silo_copy, from_silo, to_silo, tonnes_moved))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos ({name}, {into}) do not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = sum(self._silos[name].values())
        name_copy = copy.deepcopy(self._silos[name])
        into_copy = copy.deepcopy(self._silos[into])
        for grain, tonnes in copy.copy(self._silos[name]).items():
            self.unload(name, grain, tonnes)
            self.load(into, grain, tonnes)
        del self._silos[name]
        self._history.append(('demolish_silo', name_copy, into_copy, name, into, tonnes_moved))
        return tonnes_moved

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        operation, *args = self._history.pop()
        if operation == 'add_silo':
            del self._silos[args[0]]
        elif operation == 'load':
            silo, grain, previous_amount = args
            self._silos[silo][grain] = previous_amount
            if not self._silos[silo][grain]:
                del self._silos[silo][grain]
        elif operation == 'unload':
            silo, grain, previous_amount = args
            self._silos[silo][grain] = previous_amount
        elif operation == 'blend_into':
            from_silo_copy, to_silo_copy, from_silo, to_silo, tonnes_moved = args
            for grain, tonnes in from_silo_copy.items():
                self.unload(to_silo, grain, tonnes)
                self.load(from_silo, grain, tonnes)
        elif operation == 'demolish_silo':
            name_copy, into_copy, name, into, tonnes_moved = args
            for grain, tonnes in name_copy.items():
                self.unload(into, grain, tonnes)
                self.load(name, grain, tonnes)
            self._silos[name] = name_copy
            self._silos[into] = into_copy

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
