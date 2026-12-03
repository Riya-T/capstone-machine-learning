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

    def _record_change(self, method_name, from_silo=None, to_silo=None, grain=None, tonnes=None):
        self._history.append((method_name, from_silo, to_silo, grain, tonnes))

    def _undo_last_change(self):
        if not self._history:
            raise SiloError("Nothing left to undo")

        method_name, from_silo, to_silo, grain, tonnes = self._history.pop()

        if method_name == 'add_silo':
            self._silo_names.remove(from_silo)
            del self._silo_grains[from_silo]
        elif method_name == 'load':
            self._silo_grains[from_silo][grain] -= tonnes
            if self._silo_grains[from_silo][grain] == 0:
                del self._silo_grains[from_silo][grain]
        elif method_name == 'unload':
            self._silo_grains[from_silo][grain] += tonnes
        elif method_name == 'blend_into':
            for grain, tonnes in copy.deepcopy(self._silo_grains[to_silo]).items():
                if to_silo not in self._silo_names:
                    raise KeyError(f"Silo '{to_silo}' does not exist")
                if tonnes <= 0:
                    raise ValueError('Tonnes must be greater than 0')
                if grain not in self._silo_grains[to_silo]:
                    raise NotEnoughGrain(f"Silo '{to_silo}' does not have {grain}")
                if self._silo_grains[to_silo][grain] < tonnes:
                    raise NotEnoughGrain(f"Silo '{to_silo}' does not have enough {grain}")
                self._silo_grains[to_silo][grain] -= tonnes
                if self._silo_grains[to_silo][grain] == 0:
                    del self._silo_grains[to_silo][grain]
                if from_silo not in self._silo_names:
                    raise KeyError(f"Silo '{from_silo}' does not exist")
                if tonnes <= 0:
                    raise ValueError('Tonnes must be greater than 0')
                if grain not in self._silo_grains[from_silo]:
                    self._silo_grains[from_silo][grain] = 0
                self._silo_grains[from_silo][grain] += tonnes
        elif method_name == 'demolish_silo':
            for grain, tonnes in copy.deepcopy(self._silo_grains[into]).items():
                if into not in self._silo_names:
                    raise KeyError(f"Silo '{into}' does not exist")
                if tonnes <= 0:
                    raise ValueError('Tonnes must be greater than 0')
                if grain not in self._silo_grains[into]:
                    raise NotEnoughGrain(f"Silo '{into}' does not have {grain}")
                if self._silo_grains[into][grain] < tonnes:
                    raise NotEnoughGrain(f"Silo '{into}' does not have enough {grain}")
                self._silo_grains[into][grain] -= tonnes
                if self._silo_grains[into][grain] == 0:
                    del self._silo_grains[into][grain]
                if from_silo not in self._silo_names:
                    raise KeyError(f"Silo '{from_silo}' does not exist")
                if tonnes <= 0:
                    raise ValueError('Tonnes must be greater than 0')
                if grain not in self._silo_grains[from_silo]:
                    self._silo_grains[from_silo][grain] = 0
                self._silo_grains[from_silo][grain] += tonnes
            self._silo_names.insert(self._silo_names.index(into) + 1, from_silo)
            self._silo_grains[from_silo] = copy.deepcopy(self._silo_grains[into])

    def add_silo(self, name: str) -> None:
        if name in self._silo_names:
            raise SiloError(f"Silo '{name}' already exists")
        self._silo_names.append(name)
        self._silo_grains[name] = {}
        self._record_change('add_silo', from_silo=name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._silo_grains[silo][grain] += tonnes
        self._record_change('load', from_silo=silo, grain=grain, tonnes=tonnes)

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            raise NotEnoughGrain(f"Silo '{silo}' does not have {grain}")
        if self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Silo '{silo}' does not have enough {grain}")
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]
        self._record_change('unload', from_silo=silo, grain=grain, tonnes=tonnes)

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' does not exist")
        if to_silo not in self._silo_names:
            raise KeyError(f"Silo '{to_silo}' does not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = 0
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            if from_silo not in self._silo_names:
                raise KeyError(f"Silo '{from_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[from_silo]:
                raise NotEnoughGrain(f"Silo '{from_silo}' does not have {grain}")
            if self._silo_grains[from_silo][grain] < tonnes:
                raise NotEnoughGrain(f"Silo '{from_silo}' does not have enough {grain}")
            self._silo_grains[from_silo][grain] -= tonnes
            if self._silo_grains[from_silo][grain] == 0:
                del self._silo_grains[from_silo][grain]
            if to_silo not in self._silo_names:
                raise KeyError(f"Silo '{to_silo}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[to_silo]:
                self._silo_grains[to_silo][grain] = 0
            self._silo_grains[to_silo][grain] += tonnes
            tonnes_moved += tonnes
        self._record_change('blend_into', from_silo=from_silo, to_silo=to_silo, tonnes=tonnes_moved)
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silo_names:
            raise KeyError(f"Silo '{name}' does not exist")
        if into not in self._silo_names:
            raise KeyError(f"Silo '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = 0
        for grain, tonnes in copy.deepcopy(self._silo_grains[name]).items():
            if name not in self._silo_names:
                raise KeyError(f"Silo '{name}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[name]:
                raise NotEnoughGrain(f"Silo '{name}' does not have {grain}")
            if self._silo_grains[name][grain] < tonnes:
                raise NotEnoughGrain(f"Silo '{name}' does not have enough {grain}")
            self._silo_grains[name][grain] -= tonnes
            if self._silo_grains[name][grain] == 0:
                del self._silo_grains[name][grain]
            if into not in self._silo_names:
                raise KeyError(f"Silo '{into}' does not exist")
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silo_grains[into]:
                self._silo_grains[into][grain] = 0
            self._silo_grains[into][grain] += tonnes
            tonnes_moved += tonnes
        del self._silo_names[self._silo_names.index(name)]
        del self._silo_grains[name]
        self._record_change('demolish_silo', from_silo=name, to_silo=into, tonnes=tonnes_moved)
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if grain not in self._silo_grains[silo]:
            return 0
        return self._silo_grains[silo][grain]

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(grain for grain in self._silo_grains[silo] if self._silo_grains[silo][grain] > 0)

    def get_silos(self) -> list[str]:
        return self._silo_names

    def undo(self) -> None:
        self._undo_last_change()
