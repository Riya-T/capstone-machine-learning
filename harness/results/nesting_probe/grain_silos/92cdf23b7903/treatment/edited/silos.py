import copy

class SiloError(Exception):
    pass

class NotEnoughGrain(SiloError):
    pass

class Silos:
    def __init__(self):
        self._silo_grains = {}
        self._silo_names = []
        self._history = []

    def add_silo(self, name):
        if name in self._silo_names:
            raise SiloError(f"Silos already has a silo named '{name}'")
        self._history.append({
            'method': 'add_silo',
            'args': (name,),
            'state': (copy.deepcopy(self._silo_grains), copy.deepcopy(self._silo_names))
        })
        self._silo_names.append(name)
        self._silo_grains[name] = {}

    def load(self, silo, grain, tonnes):
        self._load(silo, grain, tonnes)

    def _load(self, silo, grain, tonnes):
        if tonnes <= 0:
            raise ValueError("Cannot load non-positive tonnes of grain")
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._history.append({
            'method': '_load',
            'args': (silo, grain, tonnes),
            'state': (copy.deepcopy(self._silo_grains), copy.deepcopy(self._silo_names))
        })
        self._silo_grains[silo][grain] += tonnes

    def unload(self, silo, grain, tonnes):
        self._unload(silo, grain, tonnes)

    def _unload(self, silo, grain, tonnes):
        if tonnes <= 0:
            raise ValueError("Cannot unload non-positive tonnes of grain")
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        if grain not in self._silo_grains[silo] or self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough tonnes of '{grain}' in silo '{silo}'")
        self._history.append({
            'method': '_unload',
            'args': (silo, grain, tonnes),
            'state': (copy.deepcopy(self._silo_grains), copy.deepcopy(self._silo_names))
        })
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo, to_silo):
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' or '{to_silo}' is not in use")
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silo_grains[from_silo]).items():
            tonnes_moved += tonnes
            self._unload(from_silo, grain, tonnes)
            self._load(to_silo, grain, tonnes)
        self._history.append({
            'method': 'blend_into',
            'args': (from_silo, to_silo),
            'state': (copy.deepcopy(self._silo_grains), copy.deepcopy(self._silo_names))
        })
        return tonnes_moved

    def demolish_silo(self, name, into):
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        if name not in self._silo_names or into not in self._silo_names:
            raise KeyError(f"Silo '{name}' or '{into}' is not in use")
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silo_grains[name]).items():
            tonnes_moved += tonnes
            self._unload(name, grain, tonnes)
            self._load(into, grain, tonnes)
        del self._silo_grains[name]
        self._silo_names.remove(name)
        self._history.append({
            'method': 'demolish_silo',
            'args': (name, into),
            'state': (copy.deepcopy(self._silo_grains), copy.deepcopy(self._silo_names))
        })
        return tonnes_moved

    def undo(self):
        if not self._history:
            raise SiloError("Nothing to undo")
        last_change = self._history.pop()
        self._silo_grains, self._silo_names = last_change['state']

    def get_tonnes(self, silo, grain):
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        return self._silo_grains[silo].get(grain, 0)

    def get_grains(self, silo):
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        return sorted(grain for grain, tonnes in self._silo_grains[silo].items() if tonnes > 0)

    def get_silos(self):
        return self._silo_names.copy()
