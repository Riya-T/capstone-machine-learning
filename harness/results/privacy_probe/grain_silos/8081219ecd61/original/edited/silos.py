class SiloError(Exception):
    pass


class NotEnoughGrain(SiloError):
    pass


class Silos:
    def __init__(self):
        self.silos = {}
        self.silo_order = []
        self.history = []

    def add_silo(self, name: str) -> None:
        if name in self.silos:
            raise SiloError(f"Silo '{name}' already exists")
        self._record_operation("add_silo", name)
        self.silos[name] = {}
        self.silo_order.append(name)

    def get_silos(self) -> list[str]:
        return self.silo_order

    def load(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        self._record_operation("load", silo, grain, tonnes)
        self.silos[silo][grain] = self.silos[silo].get(grain, 0) + tonnes

    def unload(self, silo: str, grain: str, tonnes: int) -> None:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        if tonnes <= 0:
            raise ValueError("Tonnage must be greater than 0")
        if grain not in self.silos[silo] or self.silos[silo][grain] < tonnes:
            raise NotEnoughGrain(f"Not enough {grain} in silo '{silo}'")
        self._record_operation("unload", silo, grain, tonnes)
        self.silos[silo][grain] -= tonnes
        if self.silos[silo][grain] == 0:
            del self.silos[silo][grain]

    def blend_into(self, from_silo: str, to_silo: str) -> int:
        if from_silo not in self.silos or to_silo not in self.silos:
            raise KeyError(f"One or both silos '{from_silo}' and '{to_silo}' do not exist")
        if from_silo == to_silo:
            raise ValueError("Cannot blend into the same silo")
        tonnes_moved = 0
        from_silo_state = self.silos[from_silo].copy()
        to_silo_state = self.silos[to_silo].copy()
        self._record_operation("blend_into", from_silo, to_silo, tonnes_moved, from_silo_state, to_silo_state)
        for grain, tonnes in list(self.silos[from_silo].items()):
            tonnes_moved += tonnes
            self.silos[to_silo][grain] = self.silos[to_silo].get(grain, 0) + tonnes
            del self.silos[from_silo][grain]
        return tonnes_moved

    def demolish_silo(self, name: str, into: str) -> int:
        if name not in self.silos or into not in self.silos:
            raise KeyError(f"One or both silos '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot demolish into the same silo")
        tonnes_moved = 0
        name_silo_state = self.silos[name].copy()
        into_silo_state = self.silos[into].copy()
        self._record_operation("demolish_silo", name, into, tonnes_moved, name_silo_state, into_silo_state)
        for grain, tonnes in list(self.silos[name].items()):
            tonnes_moved += tonnes
            self.silos[into][grain] = self.silos[into].get(grain, 0) + tonnes
            del self.silos[name][grain]
        del self.silos[name]
        self.silo_order.remove(name)
        return tonnes_moved

    def get_tonnes(self, silo: str, grain: str) -> int:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return self.silos[silo].get(grain, 0)

    def get_grains(self, silo: str) -> list[str]:
        if silo not in self.silos:
            raise KeyError(f"Silo '{silo}' does not exist")
        return sorted(self.silos[silo].keys())

    def undo(self) -> None:
        if not self.history:
            raise SiloError("Nothing to undo")
        operation = self.history.pop()
        method_name = operation["method"]
        args = operation["args"]
        silos_before = operation["silos"]
        silo_order_before = operation["silo_order"]
        if method_name == "add_silo":
            self._undo_add_silo(*args, silos_before, silo_order_before)
        elif method_name == "load":
            self._undo_load(*args, silos_before, silo_order_before)
        elif method_name == "unload":
            self._undo_unload(*args, silos_before, silo_order_before)
        elif method_name == "blend_into":
            self._undo_blend_into(*args, silos_before, silo_order_before)
        elif method_name == "demolish_silo":
            self._undo_demolish_silo(*args, silos_before, silo_order_before)

    def _record_operation(self, method_name: str, *args) -> None:
        self.history.append({
            "method": method_name,
            "args": args,
            "silos": self.silos.copy(),
            "silo_order": self.silo_order.copy()
        })

    def _undo_add_silo(self, name: str, silos: dict, silo_order: list) -> None:
        del self.silos[name]
        self.silo_order = silo_order

    def _undo_load(self, silo: str, grain: str, tonnes: int, silos: dict, silo_order: list) -> None:
        self.silos = silos.copy()
        self.silo_order = silo_order
        if tonnes > 0:
            self.silos[silo][grain] -= tonnes
            if self.silos[silo][grain] == 0:
                del self.silos[silo][grain]

    def _undo_unload(self, silo: str, grain: str, tonnes: int, silos: dict, silo_order: list) -> None:
        self.silos = silos.copy()
        self.silo_order = silo_order
        self.silos[silo][grain] = self.silos[silo].get(grain, 0) + tonnes

    def _undo_blend_into(self, from_silo: str, to_silo: str, tonnes_moved: int, from_silo_state: dict, to_silo_state: dict, silos: dict, silo_order: list) -> None:
        self.silos = silos.copy()
        self.silo_order = silo_order
        self.silos[from_silo] = from_silo_state.copy()
        self.silos[to_silo] = to_silo_state.copy()

    def _undo_demolish_silo(self, name: str, into: str, tonnes_moved: int, name_silo_state: dict, into_silo_state: dict, silos: dict, silo_order: list) -> None:
        self.silos = silos.copy()
        self.silo_order = silo_order
        self.silos[name] = name_silo_state.copy()
        self.silos[into] = into_silo_state.copy()
        self.silo_order.append(name)
