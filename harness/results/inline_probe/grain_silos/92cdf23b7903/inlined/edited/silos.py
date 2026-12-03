import copy

class SiloError(Exception):
    pass

class NotEnoughGrain(SiloError):
    pass

class Silos:
    def __init__(self):
        self._silo_grains = {}
        self._silo_names = []
        self._operation_stack = []

    def _record_operation(self, method_name, args, kwargs, before_state):
        self._operation_stack.append((method_name, args, kwargs, before_state))

    def _undo_operation(self):
        if not self._operation_stack:
            raise SiloError("Nothing left to undo")
        method_name, args, kwargs, before_state = self._operation_stack.pop()
        self._silo_grains = copy.deepcopy(before_state['silo_grains'])
        self._silo_names = before_state['silo_names'].copy()

    def add_silo(self, name):
        if name in self._silo_names:
            raise SiloError(f"Silos already has a silo named '{name}'")
        before_state = {
            'silo_grains': copy.deepcopy(self._silo_grains),
            'silo_names': self._silo_names.copy()
        }
        self._record_operation('add_silo', (name,), {}, before_state)
        self._silo_names.append(name)
        self._silo_grains[name] = {}

    def load(self, silo, grain, tonnes):
        if tonnes <= 0:
            raise ValueError("Cannot load non-positive tonnes of grain")
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        before_state = {
            'silo_grains': copy.deepcopy(self._silo_grains),
            'silo_names': self._silo_names.copy()
        }
        self._record_operation('load', (silo, grain, tonnes), {}, before_state)
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        self._silo_grains[silo][grain] += tonnes

    def unload(self, silo, grain, tonnes):
        if tonnes <= 0:
            raise ValueError("Cannot unload non-positive tonnes of grain")
        if silo not in self._silo_names:
            raise KeyError(f"Silo '{silo}' is not in use")
        if grain not in self._silo_grains[silo] or self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough tonnes of '{grain}' in silo '{silo}'")
        before_state = {
            'silo_grains': copy.deepcopy(self._silo_grains),
            'silo_names': self._silo_names.copy()
        }
        self._record_operation('unload', (silo, grain, tonnes), {}, before_state)
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo, to_silo):
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' or '{to_silo}' is not in use")
        before_state = {
            'silo_grains': copy.deepcopy(self._silo_grains),
            'silo_names': self._silo_names.copy()
        }
        self._record_operation('blend_into', (from_silo, to_silo), {}, before_state)
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silo_grains[from_silo]).items():
            tonnes_moved += tonnes
            if tonnes <= 0:
                raise ValueError('Cannot unload non-positive tonnes of grain')
            if from_silo not in self._silo_names:
                raise KeyError(f"Silo '{from_silo}' is not in use")
            if grain not in self._silo_grains[from_silo] or self._silo_grains[from_silo][grain] < tonnes:
                raise NotEnoughGrain(f"Not enough tonnes of '{grain}' in silo '{from_silo}'")
            self._silo_grains[from_silo][grain] -= tonnes
            if self._silo_grains[from_silo][grain] == 0:
                del self._silo_grains[from_silo][grain]
            if tonnes <= 0:
                raise ValueError('Cannot load non-positive tonnes of grain')
            if to_silo not in self._silo_names:
                raise KeyError(f"Silo '{to_silo}' is not in use")
            if grain not in self._silo_grains[to_silo]:
                self._silo_grains[to_silo][grain] = 0
            self._silo_grains[to_silo][grain] += tonnes
        return tonnes_moved

    def demolish_silo(self, name, into):
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        if name not in self._silo_names or into not in self._silo_names:
            raise KeyError(f"Silo '{name}' or '{into}' is not in use")
        before_state = {
            'silo_grains': copy.deepcopy(self._silo_grains),
            'silo_names': self._silo_names.copy()
        }
        self._record_operation('demolish_silo', (name, into), {}, before_state)
        tonnes_moved = 0
        for grain, tonnes in copy.copy(self._silo_grains[name]).items():
            tonnes_moved += tonnes
            if tonnes <= 0:
                raise ValueError('Cannot unload non-positive tonnes of grain')
            if name not in self._silo_names:
                raise KeyError(f"Silo '{name}' is not in use")
            if grain not in self._silo_grains[name] or self._silo_grains[name][grain] < tonnes:
                raise NotEnoughGrain(f"Not enough tonnes of '{grain}' in silo '{name}'")
            self._silo_grains[name][grain] -= tonnes
            if self._silo_grains[name][grain] == 0:
                del self._silo_grains[name][grain]
            if tonnes <= 0:
                raise ValueError('Cannot load non-positive tonnes of grain')
            if into not in self._silo_names:
                raise KeyError(f"Silo '{into}' is not in use")
            if grain not in self._silo_grains[into]:
                self._silo_grains[into][grain] = 0
            self._silo_grains[into][grain] += tonnes
        del self._silo_grains[name]
        self._silo_names.remove(name)
        return tonnes_moved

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

    def undo(self):
        self._undo_operation()
