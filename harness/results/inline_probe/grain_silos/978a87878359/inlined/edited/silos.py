import copy

class SiloError(Exception):
    pass

class NotEnoughGrain(SiloError):
    pass

class Silos:
    def __init__(self):
        self._silos = {}
        self._order = []
        self._history = []  # List to store the history of changes

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silos already exists: {name}")
        # Save the current state before making the change
        self._history.append((copy.deepcopy(self._silos), copy.deepcopy(self._order), 'add_silo'))
        self._silos[name] = {}
        self._order.append(name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        # Save the current state before making the change
        self._history.append((copy.deepcopy(self._silos), copy.deepcopy(self._order), 'load'))
        if grain not in self._silos[silo]:
            self._silos[silo][grain] = 0
        self._silos[silo][grain] += tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo not found: {silo}")
        if tonnes <= 0:
            raise ValueError("Tonnes must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in {silo}")
        # Save the current state before making the change
        self._history.append((copy.deepcopy(self._silos), copy.deepcopy(self._order), 'unload'))
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"Silo not found: {from_silo} or {to_silo}")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        tonnes_moved = 0
        # Save the current state before making the change
        self._history.append((copy.deepcopy(self._silos), copy.deepcopy(self._order), 'blend_into'))
        for grain, tonnes in copy.copy(self._silos[from_silo]).items():
            if from_silo not in self._silos:
                raise KeyError(f'Silo not found: {from_silo}')
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silos[from_silo] or self._silos[from_silo][grain] < tonnes:
                raise NotEnoughGrain(f'Not enough {grain} in {from_silo}')
            self._silos[from_silo][grain] -= tonnes
            if self._silos[from_silo][grain] == 0:
                del self._silos[from_silo][grain]
            if to_silo not in self._silos:
                raise KeyError(f'Silo not found: {to_silo}')
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silos[to_silo]:
                self._silos[to_silo][grain] = 0
            self._silos[to_silo][grain] += tonnes
            tonnes_moved += tonnes
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"Silo not found: {name} or {into}")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        tonnes_moved = 0
        # Save the current state before making the change
        self._history.append((copy.deepcopy(self._silos), copy.deepcopy(self._order), 'demolish_silo'))
        for grain, tonnes in copy.copy(self._silos[name]).items():
            if name not in self._silos:
                raise KeyError(f'Silo not found: {name}')
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silos[name] or self._silos[name][grain] < tonnes:
                raise NotEnoughGrain(f'Not enough {grain} in {name}')
            self._silos[name][grain] -= tonnes
            if self._silos[name][grain] == 0:
                del self._silos[name][grain]
            if into not in self._silos:
                raise KeyError(f'Silo not found: {into}')
            if tonnes <= 0:
                raise ValueError('Tonnes must be greater than 0')
            if grain not in self._silos[into]:
                self._silos[into][grain] = 0
            self._silos[into][grain] += tonnes
            tonnes_moved += tonnes
        del self._silos[name]
        self._order.remove(name)
        return tonnes_moved

    def undo(self) -> None:
        if not self._history:
            raise SiloError("Nothing to undo")
        # Restore the previous state
        previous_silos, previous_order, _ = self._history.pop()
        self._silos = previous_silos
        self._order = previous_order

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
