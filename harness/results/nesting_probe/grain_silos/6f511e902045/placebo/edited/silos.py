import copy

class SiloError(Exception):
    pass

class NotEnoughGrain(SiloError):
    pass

class Silos:
    def __init__(self):
        self._silo_grains = {}
        self._history = []  # History of operations

    def add_silo(self, name):
        if name in self._silo_grains:
            raise SiloError(f"Silo '{name}' already exists")
        self._history.append(('add_silo', name, None))  # Record the operation
        self._silo_grains[name] = {}

    def load(self, silo, grain, tonnes):
        self._load(silo, grain, tonnes)

    def _load(self, silo, grain, tonnes):
        if silo not in self._silo_grains:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot load 0 or negative tonnes of grain")
        if grain not in self._silo_grains[silo]:
            self._silo_grains[silo][grain] = 0
        original_state = copy.deepcopy(self._silo_grains)  # Save the current state
        self._silo_grains[silo][grain] += tonnes
        self._history.append(('_load', silo, grain, tonnes, original_state))  # Record the operation

    def unload(self, silo, grain, tonnes):
        self._unload(silo, grain, tonnes)

    def _unload(self, silo, grain, tonnes):
        if silo not in self._silo_grains:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Cannot unload 0 or negative tonnes of grain")
        if grain not in self._silo_grains[silo] or self._silo_grains[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        original_state = copy.deepcopy(self._silo_grains)  # Save the current state
        self._silo_grains[silo][grain] -= tonnes
        if self._silo_grains[silo][grain] == 0:
            del self._silo_grains[silo][grain]
        self._history.append(('_unload', silo, grain, tonnes, original_state))  # Record the operation

    def blend_into(self, from_silo, to_silo):
        if from_silo not in self._silo_grains or to_silo not in self._silo_grains:
            raise KeyError("One or both silos do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        original_state = copy.deepcopy(self._silo_grains)  # Save the current state
        tonnes_moved = sum(self._silo_grains[from_silo].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            self.unload(from_silo, grain, tonnes)
            self.load(to_silo, grain, tonnes)
        self._history.append(('blend_into', from_silo, to_silo, tonnes_moved, original_state))  # Record the operation
        return tonnes_moved

    def demolish_silo(self, name, into):
        if name not in self._silo_grains or into not in self._silo_grains:
            raise KeyError("One or both silos do not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        original_state = copy.deepcopy(self._silo_grains)  # Save the current state
        tonnes_moved = sum(self._silo_grains[name].values())
        for grain, tonnes in copy.deepcopy(self._silo_grains[name]).items():
            self.unload(name, grain, tonnes)
            self.load(into, grain, tonnes)
        del self._silo_grains[name]
        self._history.append(('demolish_silo', name, into, tonnes_moved, original_state))  # Record the operation
        return tonnes_moved

    def get_tonnes(self, silo, grain):
        if silo not in self._silo_grains:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self._silo_grains[silo].get(grain, 0)

    def get_grains(self, silo):
        if silo not in self._silo_grains:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(grain for grain in self._silo_grains[silo])

    def get_silos(self):
        return list(self._silo_grains)

    def undo(self):
        if not self._history:
            raise SiloError("Nothing left to undo")
        operation, *args, original_state = self._history.pop()
        self._silo_grains = original_state  # Revert to the original state
        if operation == '_load':
            self._unload(args[0], args[1], args[2])
        elif operation == '_unload':
            self._load(args[0], args[1], args[2])
        elif operation == 'blend_into':
            self._blend_from_into(args[1], args[0], args[3])
        elif operation == 'demolish_silo':
            self._rebuild_silo(args[0], args[1], args[3])

    def _blend_from_into(self, from_silo, to_silo, tonnes_moved):
        original_state = copy.deepcopy(self._silo_grains)
        for grain, tonnes in copy.deepcopy(self._silo_grains[from_silo]).items():
            self.unload(from_silo, grain, tonnes)
            self.load(to_silo, grain, tonnes)
        self._history.append(('_blend_from_into', from_silo, to_silo, tonnes_moved, original_state))

    def _rebuild_silo(self, name, into, tonnes_moved):
        original_state = copy.deepcopy(self._silo_grains)
        for grain, tonnes in copy.deepcopy(self._silo_grains[into]).items():
            self.unload(into, grain, tonnes)
            self.load(name, grain, tonnes)
        self._silo_grains[name] = {}
        self._history.append(('_rebuild_silo', name, into, tonnes_moved, original_state))
