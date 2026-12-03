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
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        if tonnes <= 0:
            raise ValueError("Cannot load 0 tonnes of grain")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._silo_grains[silo][grain] += tonnes
        self._history.append(('load', (silo, grain, tonnes), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"{silo!r} is not a silo")
        if tonnes <= 0:
            raise ValueError("Cannot unload 0 tonnes of grain")
        if grain not in self._silo_grains[silo] or self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain!r} in {silo!r} to unload {tonnes} tonnes")
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]
        self._history.append(('unload', (silo, grain, tonnes), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"One or both of {from_silo!r} and {to_silo!r} is not a silo")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = sum(self._silo_grains[from_silo].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            if tonnes > 0:
                self._silo_grains[from_silo][grain] -= tonnes
                if self._silo_grains[from_silo][grain] == 0:
                    del self._silo_grains[from_silo][grain]
                if grain not in self._silo_grains[to_silo]:
                    self._silo_grains[to_silo][grain] = 0
                self._silo_grains[to_silo][grain] += tonnes
        self._history.append(('blend_into', (from_silo, to_silo), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silo_names or into not in self._silo_names:
            raise KeyError(f"One or both of {name!r} and {into!r} is not a silo")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = sum(self._silo_grains[name].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[name]).items():
            if tonnes > 0:
                self._silo_grains[name][grain] -= tonnes
                if self._silo_grains[name][grain] == 0:
                    del self._silo_grains[name][grain]
                if grain not in self._silo_grains[into]:
                    self._silo_grains[into][grain] = 0
                self._silo_grains[into][grain] += tonnes
        del self._silo_grains[name]
        self._silo_names.remove(name)
        self._history.append(('demolish_silo', (name, into), copy.deepcopy(self._silo_names), copy.deepcopy(self._silo_grains)))
        return tonnes_moved

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        action, args, old_silo_names, old_silo_grains = self._history.pop()
        if action == 'add_silo':
            self._silo_names.pop()
            del self._silo_grains[args[0]]
        elif action == 'load':
            silo, grain, tonnes = args
            self._silo_grains[silo][grain] -= tonnes
            if self._silo_grains[silo][grain] == 0:
                del self._silo_grains[silo][grain]
        elif action == 'unload':
            silo, grain, tonnes = args
            self._silo_grains[silo][grain] += tonnes
        elif action == 'blend_into':
            from_silo, to_silo = args
            for grain, tonnes in copy.deepcopy(self._silo_grains[to_silo]).items():
                self._silo_grains[to_silo][grain] -= tonnes
                if self._silo_grains[to_silo][grain] == 0:
                    del self._silo_grains[to_silo][grain]
                if grain not in self._silo_grains[from_silo]:
                    self._silo_grains[from_silo][grain] = 0
                self._silo_grains[from_silo][grain] += tonnes
        elif action == 'demolish_silo':
            name, into = args
            self._silo_names.append(name)
            self._silo_grains[name] = {}
            for grain, tonnes in copy.deepcopy(self._silo_grains[into]).items():
                self._silo_grains[into][grain] -= tonnes
                if self._silo_grains[into][grain] == 0:
                    del self._silo_grains[into][grain]
                if grain not in self._silo_grains[name]:
                    self._silo_grains[name][grain] = 0
                self._silo_grains[name][grain] += tonnes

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
