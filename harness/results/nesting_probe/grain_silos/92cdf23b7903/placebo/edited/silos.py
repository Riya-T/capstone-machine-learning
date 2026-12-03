import copy


class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silo_grains = {}
        self._silo_names = []
        self._undo_stack = []
        self._recorded_state = []

    def add_silo(self, name):
        if name in self._silo_names:
            raise SiloError(f"Silos already has a silo named '{name}'")
        original_state = copy.deepcopy((self._silo_grains, self._silo_names))
        self._recorded_state.append(original_state)
        self._undo_stack.append(('remove_silo', name))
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
        original_state = copy.deepcopy((self._silo_grains, self._silo_names))
        self._recorded_state.append(original_state)
        self._undo_stack.append(('unload', silo, grain, tonnes, original_state))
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
        original_state = copy.deepcopy((self._silo_grains, self._silo_names))
        self._recorded_state.append(original_state)
        self._undo_stack.append(('load', silo, grain, tonnes, original_state))
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def blend_into(self, from_silo, to_silo):
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        if from_silo not in self._silo_names or to_silo not in self._silo_names:
            raise KeyError(f"Silo '{from_silo}' or '{to_silo}' is not in use")
        tonnes_moved = 0
        original_state = copy.deepcopy((self._silo_grains, self._silo_names))
        self._recorded_state.append(original_state)
        for grain, tonnes in copy.copy(self._silo_grains[from_silo]).items():
            tonnes_moved += tonnes
            self.unload(from_silo, grain, tonnes)
            self.load(to_silo, grain, tonnes)
        self._undo_stack.append(('demolish_silo', from_silo, to_silo, tonnes_moved, original_state))
        return tonnes_moved

    def demolish_silo(self, name, into):
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        if name not in self._silo_names or into not in self._silo_names:
            raise KeyError(f"Silo '{name}' or '{into}' is not in use")
        tonnes_moved = 0
        original_state = copy.deepcopy((self._silo_grains, self._silo_names))
        self._recorded_state.append(original_state)
        for grain, tonnes in copy.copy(self._silo_grains[name]).items():
            tonnes_moved += tonnes
            self.unload(name, grain, tonnes)
            self.load(into, grain, tonnes)
        self._undo_stack.append(('add_silo', name, original_state))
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
        if not self._undo_stack:
            raise SiloError("Nothing to undo")
        action, *args = self._undo_stack.pop()
        if action == 'add_silo':
            self._undo_add_silo(args[0])
        elif action == 'remove_silo':
            self._undo_remove_silo(args[0])
        elif action == 'load':
            self._undo_load(args[0], args[1], args[2], args[3])
        elif action == 'unload':
            self._undo_unload(args[0], args[1], args[2], args[3])
        elif action == 'blend_into':
            self._undo_blend_into(args[0], args[1], args[2], args[3])
        elif action == 'demolish_silo':
            self._undo_demolish_silo(args[0], args[1], args[2], args[3])

    def _undo_add_silo(self, name):
        self._undo_stack.append(('add_silo', name))
        self._silo_names.remove(name)
        del self._silo_grains[name]

    def _undo_remove_silo(self, name):
        self._undo_stack.append(('remove_silo', name))
        self._silo_names.append(name)
        self._silo_grains[name] = {}

    def _undo_load(self, silo, grain, tonnes, original_state):
        self._undo_stack.append(('load', silo, grain, tonnes, copy.deepcopy((self._silo_grains, self._silo_names))))
        self._silo_grains, self._silo_names = original_state
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]

    def _undo_unload(self, silo, grain, tonnes, original_state):
        self._undo_stack.append(('unload', silo, grain, tonnes, copy.deepcopy((self._silo_grains, self._silo_names))))
        self._silo_grains, self._silo_names = original_state
        self._silo_grains[silo][grain] += tonnes

    def _undo_blend_into(self, from_silo, to_silo, tonnes_moved, original_state):
        self._undo_stack.append(('blend_into', from_silo, to_silo, tonnes_moved, copy.deepcopy((self._silo_grains, self._silo_names))))
        self._silo_grains, self._silo_names = original_state
        for grain, tonnes in copy.copy(self._silo_grains[to_silo]).items():
            self.unload(to_silo, grain, tonnes)
            self.load(from_silo, grain, tonnes)

    def _undo_demolish_silo(self, name, into, tonnes_moved, original_state):
        self._undo_stack.append(('demolish_silo', name, into, tonnes_moved, copy.deepcopy((self._silo_grains, self._silo_names))))
        self._silo_grains, self._silo_names = original_state
        for grain, tonnes in copy.copy(self._silo_grains[into]).items():
            self.unload(into, grain, tonnes)
            self.load(name, grain, tonnes)
        self._silo_names.append(name)
        self._silo_grains[name] = {}
