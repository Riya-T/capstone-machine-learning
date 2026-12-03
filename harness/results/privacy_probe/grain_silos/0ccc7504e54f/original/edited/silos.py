class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self.silos = {}
        self.silo_order = []
        self.operation_stack = []

    def add_silo(self, name: str) -> None:
        if name in self.silos:
            raise SiloError(f"Silo '{name}' already exists")
        self.operation_stack.append(('add_silo', name))
        self.silos[name] = {}
        self.silo_order.append(name)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        self.operation_stack.append(('load', silo, grain, tonnes))
        self.silos[silo][grain] = self.silos[silo].get(grain, 0) + tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self.silos[silo] or self.silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self.operation_stack.append(('unload', silo, grain, tonnes))
        self.silos[silo][grain] -= tonnes
        if self.silos[silo][grain] == 0:
            del self.silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self.silos or to_silo not in self.silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend a silo into itself")
        tonnes_moved = 0
        from_silo_copy = self.silos[from_silo].copy()
        for grain, tonnes in list(from_silo_copy.items()):
            self.silos[to_silo][grain] = self.silos[to_silo].get(grain, 0) + tonnes
            tonnes_moved += tonnes
            del self.silos[from_silo][grain]
        self.operation_stack.append(('blend_into', from_silo, to_silo, tonnes_moved, from_silo_copy))
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self.silos or into not in self.silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish a silo into itself")
        tonnes_moved = 0
        name_copy = self.silos[name].copy()
        for grain, tonnes in list(name_copy.items()):
            self.silos[into][grain] = self.silos[into].get(grain, 0) + tonnes
            tonnes_moved += tonnes
            del self.silos[name][grain]
        del self.silos[name]
        self.silo_order.remove(name)
        self.operation_stack.append(('demolish_silo', name, into, tonnes_moved, name_copy))
        return tonnes_moved

    def undo(self) -> None:
        if not self.operation_stack:
            raise SiloError("Nothing left to undo")
        operation = self.operation_stack.pop()
        match operation:
            case ('add_silo', name):
                del self.silos[name]
                self.silo_order.remove(name)
            case ('load', silo, grain, tonnes):
                self.silos[silo][grain] -= tonnes
                if self.silos[silo][grain] == 0:
                    del self.silos[silo][grain]
            case ('unload', silo, grain, tonnes):
                self.silos[silo][grain] += tonnes
            case ('blend_into', from_silo, to_silo, tonnes_moved, from_silo_copy):
                for grain, tonnes in list(self.silos[to_silo].items()):
                    self.silos[from_silo][grain] = self.silos[from_silo].get(grain, 0) + tonnes
                    del self.silos[to_silo][grain]
                self.silos[from_silo] = from_silo_copy
            case ('demolish_silo', name, into, tonnes_moved, name_copy):
                for grain, tonnes in list(self.silos[into].items()):
                    self.silos[name][grain] = self.silos[name].get(grain, 0) + tonnes
                    del self.silos[into][grain]
                self.silos[name] = name_copy
                self.silo_order.insert(self.silo_order.index(into), name)

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self.silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self.silos[silo].keys())

    def get_silos(self) -> list[str]:
        return self.silo_order
