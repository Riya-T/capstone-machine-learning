class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self._silos = {}
        self._silo_order = []
        self._operation_stack = []

    def _record_operation(self, method_name, args, before_state):
        self._operation_stack.append((method_name, args, before_state))

    def add_silo(self, name: str) -> None:
        if name in self._silos:
            raise SiloError(f"Silo '{name}' already exists")
        before_state = (self._silos.copy(), self._silo_order.copy())
        self._silos[name] = {}
        self._silo_order.append(name)
        self._record_operation("add_silo", (name,), before_state)

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        before_state = (self._silos.copy(), self._silo_order.copy())
        self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes
        self._record_operation("load", (silo, grain, tonnes), before_state)

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self._silos[silo] or self._silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        before_state = (self._silos.copy(), self._silo_order.copy())
        self._silos[silo][grain] -= tonnes
        if self._silos[silo][grain] == 0:
            del self._silos[silo][grain]
        self._record_operation("unload", (silo, grain, tonnes), before_state)

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self._silos or to_silo not in self._silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        before_state = (self._silos.copy(), self._silo_order.copy())
        tonnes_moved = 0
        for grain, tonnes in list(self._silos[from_silo].items()):
            self._silos[to_silo][grain] = self._silos[to_silo].get(grain, 0) + tonnes
            tonnes_moved += tonnes
            del self._silos[from_silo][grain]
        self._record_operation("blend_into", (from_silo, to_silo), before_state)
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self._silos or into not in self._silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        before_state = (self._silos.copy(), self._silo_order.copy())
        tonnes_moved = 0
        for grain, tonnes in self._silos[name].items():
            self._silos[into][grain] = self._silos[into].get(grain, 0) + tonnes
            tonnes_moved += tonnes
        del self._silos[name]
        self._silo_order.remove(name)
        self._record_operation("demolish_silo", (name, into), before_state)
        return tonnes_moved

    def undo(self) -> None:
        if not self._operation_stack:
            raise SiloError("Nothing to undo")
        method_name, args, before_state = self._operation_stack.pop()
        if method_name == "load":
            silo, grain, tonnes = args
            self._silos[silo][grain] -= tonnes
            if self._silos[silo][grain] == 0:
                del self._silos[silo][grain]
        elif method_name == "unload":
            silo, grain, tonnes = args
            self._silos[silo][grain] = self._silos[silo].get(grain, 0) + tonnes
        elif method_name == "blend_into":
            from_silo, to_silo = args
            for grain, tonnes in list(self._silos[to_silo].items()):
                if tonnes > 0:
                    self._silos[from_silo][grain] = self._silos[from_silo].get(grain, 0) + tonnes
                    del self._silos[to_silo][grain]
        elif method_name == "demolish_silo":
            name, into = args
            for grain, tonnes in list(self._silos[into].items()):
                if tonnes > 0:
                    self._silos[name][grain] = tonnes
                    del self._silos[into][grain]
            self._silos[name] = {}
            self._silo_order.append(name)
        self._silos, self._silo_order = before_state

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self._silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self._silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self._silos[silo].keys())

    def get_silos(self) -> list[str]:
        return self._silo_order
