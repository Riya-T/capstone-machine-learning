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
            raise SiloError(f"Silo '{name}' already exists")
        self._history.append({
            'method': 'add_silo',
            'name': name,
            'state': copy.deepcopy(self._silo_grains)
        })
        self._silo_names.append(name)
        self._silo_grains[name] = {}

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        self._load(silo, grain, tonnes)

    def _load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._history.append({
            'method': '_load',
            'silo': silo,
            'grain': grain,
            'tonnes': tonnes,
            'state': copy.deepcopy(self._silo_grains)
        })
        self._silo_grains[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        self._unload(silo, grain, tonnes)

    def _unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silo_grains[silo]:
            raise NotEnoughGrain(f"Silo '{silo}' does not have {grain}")
        if self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Silo '{silo}' does not have enough {grain}")
        self._history.append({
            'method': '_unload',
            'silo': silo,
            'grain': grain,
            'tonnes': tonnes,
            'state': copy.deepcopy(self._silo_grains)
        })
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' does not exist")
        if to_silo not in self._silo_names:
            raise KeyError(f"Silo '{to_silo}' does not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = 0
        from_silo_copy = copy.deepcopy(self._silo_grains[from_silo])
        for grain, tonnes in from_silo_copy.items():
            self._unload(from_silo, grain, tonnes)
            self._load(to_silo, grain, tonnes)
            tonnes_moved += tonnes
        self._history.append({
            'method': 'blend_into',
            'from_silo': from_silo,
            'to_silo': to_silo,
            'tonnes_moved': tonnes_moved,
            'state': copy.deepcopy(self._silo_grains)
        })
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silo_names:
            raise KeyError(f"Silo '{name}' does not exist")
        if into not in self._silo_names:
            raise KeyError(f"Silo '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = 0
        name_copy = copy.deepcopy(self._silo_grains[name])
        for grain, tonnes in name_copy.items():
            self._unload(name, grain, tonnes)
            self._load(into, grain, tonnes)
            tonnes_moved += tonnes
        self._history.append({
            'method': 'demolish_silo',
            'name': name,
            'into': into,
            'tonnes_moved': tonnes_moved,
            'state': copy.deepcopy(self._silo_grains)
        })
        del self._silo_names[self._silo_names.index(name)]
        del self._silo_grains[name]
        return tonnes_moved

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        last_entry = self._history.pop()
        method = last_entry['method']
        self._silo_grains = copy.deepcopy(last_entry['state'])
        if method == 'add_silo':
            name = last_entry['name']
            self._silo_names.remove(name)
        elif method == '_load':
            silo = last_entry['silo']
            grain = last_entry['grain']
            tonnes = last_entry['tonnes']
            self._silo_grains[silo][grain] -= tonnes
            if self._silo_grains[silo][grain] == 0:
                del self._silo_grains[silo][grain]
        elif method == '_unload':
            silo = last_entry['silo']
            grain = last_entry['grain']
            tonnes = last_entry['tonnes']
            self._silo_grains[silo][grain] += tonnes
        elif method == 'blend_into':
            from_silo = last_entry['from_silo']
            to_silo = last_entry['to_silo']
            tonnes_moved = last_entry['tonnes_moved']
            for grain, tonnes in copy.deepcopy(self._silo_grains[to_silo]).items():
                if tonnes <= tonnes_moved:
                    tonnes_moved -= tonnes
                    del self._silo_grains[to_silo][grain]
                else:
                    self._silo_grains[to_silo][grain] -= tonnes_moved
                    tonnes_moved = 0
            for grain, tonnes in copy.deepcopy(last_entry['state'][from_silo]).items():
                if tonnes > 0:
                    self._silo_grains[from_silo][grain] = tonnes
        elif method == 'demolish_silo':
            name = last_entry['name']
            into = last_entry['into']
            tonnes_moved = last_entry['tonnes_moved']
            for grain, tonnes in copy.deepcopy(self._silo_grains[into]).items():
                if tonnes <= tonnes_moved:
                    tonnes_moved -= tonnes
                    del self._silo_grains[into][grain]
                else:
                    self._silo_grains[into][grain] -= tonnes_moved
                    tonnes_moved = 0
            self._silo_names.insert(self._silo_names.index(into), name)
            self._silo_grains[name] = copy.deepcopy(last_entry['state'][name])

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
