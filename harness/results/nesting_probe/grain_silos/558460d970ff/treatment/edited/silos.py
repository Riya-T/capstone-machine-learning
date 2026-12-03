import copy


class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silo_names = []
        self._silo_grains = {}
        self._history = []

    def add_silo(self, name: str) -> None:
        if name in self._silo_names:
            raise SiloError(f"Silos already has a silo named {name!r}")
        self._silo_names.append(name)
        self._silo_grains[name] = {}
        self._history.append(('add_silo', (name,), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        self._load(silo, grain, tonnes)
        self._history.append(('load', (silo, grain, tonnes), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))

    def _load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        if tonnes <= 0:
            raise ValueError("Cannot load 0 tonnes of grain")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._silo_grains[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        self._unload(silo, grain, tonnes)
        self._history.append(('unload', (silo, grain, tonnes), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))

    def _unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        if tonnes <= 0:
            raise ValueError("Cannot unload 0 tonnes of grain")
        if grain not in self._silo_grains[silo] or self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain!r} in {silo!r} to unload {tonnes} tonnes")
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"One or both of {from_silo!r} and {to_silo!r} is not a silo")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = sum(self._silo_grains[from_silo].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            self._unload(from_silo, grain, tonnes)
            self._load(to_silo, grain, tonnes)
        self._history.append(('blend_into', (from_silo, to_silo), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silo_names or into not in self._silo_names:
            raise KeyError(f"One or both of {name!r} and {into!r} is not a silo")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = sum(self._silo_grains[name].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[name]).items():
            self._unload(name, grain, tonnes)
            self._load(into, grain, tonnes)
        del self._silo_grains[name]
        self._silo_names.remove(name)
        self._history.append(('demolish_silo', (name, into), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))
        return tonnes_moved

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        action, args, old_silo_names, old_silo_grains = self._history.pop()
        if action == 'add_silo':
            self._silo_names = old_silo_names
            del self._silo_grains[args[0]]
        elif action == 'load':
            self._unload(args[0], args[1], args[2])
        elif action == 'unload':
            self._load(args[0], args[1], args[2])
        elif action == 'blend_into':
            self._blend_into(args[1], args[0])
        elif action == 'demolish_silo':
            self._silo_names.insert(self._silo_names.index(args[1]) + 1, args[0])
            self._silo_grains[args[0]] = {}
            for grain, tonnes in copy.deepcopy(self._silo_grains[args[1]]).items():
                self._unload(args[1], grain, tonnes)
                self._load(args[0], grain, tonnes)

    def _blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"One or both of {from_silo!r} and {to_silo!r} is not a silo")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = sum(self._silo_grains[from_silo].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            self._unload(from_silo, grain, tonnes)
            self._load(to_silo, grain, tonnes)
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        return self._silo_grains[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        return sorted(grain for grain in self._silo_grains[silo] if self._silo_grains[silo][grain] > 0)

    def get_silos(self) -> list[str]:
        return self._silo_names
