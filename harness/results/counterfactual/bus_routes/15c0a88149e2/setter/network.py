import copy
class RouteError(Exception):
    pass


class BusNetwork:
    def __init__(self):
        self._state = {}
        self._state["routes"] = {}
        self._state["stops"] = {}

    def _set_state(self, new):
        self._state = new

    def add_route(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["routes"]:
            raise RouteError(f"Route '{name}' already exists.")
        new["routes"][name] = []
        new["stops"][name] = set()
        self._set_state(new)

    def remove_route(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name not in new["routes"]:
            raise KeyError(f"Route '{name}' does not exist.")
        del new["routes"][name]
        del new["stops"][name]
        self._set_state(new)

    def add_stop(self, route: str, stop: str) -> None:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist.")
        if stop in new["stops"][route]:
            raise RouteError(f"Stop '{stop}' already exists on route '{route}'.")
        new["routes"][route].append(stop)
        new["stops"][route].add(stop)
        self._set_state(new)

    def remove_stop(self, route: str, stop: str) -> None:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist.")
        if stop not in new["stops"][route]:
            raise RouteError(f"Stop '{stop}' does not exist on route '{route}'.")
        new["routes"][route].remove(stop)
        new["stops"][route].remove(stop)
        self._set_state(new)

    def retire_stop(self, stop: str) -> int:
        new = copy.deepcopy(self._state)
        count = 0
        for route in new["stops"]:
            if stop in new["stops"][route]:
                new["routes"][route].remove(stop)
                new["stops"][route].remove(stop)
                count += 1
        self._set_state(new)
        return count

    def split_route(self, route: str, at_stop: str, new_route: str) -> int:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist.")
        if new_route in new["routes"]:
            raise RouteError(f"Route '{new_route}' already exists.")
        if at_stop not in new["stops"][route]:
            raise RouteError(f"Stop '{at_stop}' does not exist on route '{route}'.")

        index = new["routes"][route].index(at_stop)
        new_stops = new["routes"][route][index:]
        new["routes"][route] = new["routes"][route][:index]
        new["routes"][new_route] = new_stops
        new["stops"][new_route] = set(new_stops)

        for stop in new_stops:
            new["stops"][route].remove(stop)
            new["stops"][new_route].add(stop)

        self._set_state(new)
        return len(new_stops)

    def get_routes(self) -> list[str]:
        return list(self._state["routes"].keys())

    def get_stops(self, route: str) -> list[str]:
        if route not in self._state["routes"]:
            raise KeyError(f"Route '{route}' does not exist.")
        return self._state["routes"][route]
