import copy
class RouteError(Exception):
    pass


class BusNetwork:
    def __init__(self):
        self._state = {}
        self._state["routes"] = {}
        self._state["route_order"] = []

    def _set_state(self, new):
        self._state = new

    def add_route(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["routes"]:
            raise RouteError(f"Route '{name}' already exists")
        new["routes"][name] = []
        new["route_order"].append(name)
        self._set_state(new)

    def remove_route(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name not in new["routes"]:
            raise KeyError(f"Route '{name}' does not exist")
        del new["routes"][name]
        new["route_order"].remove(name)
        self._set_state(new)

    def add_stop(self, route: str, stop: str) -> None:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist")
        if stop in new["routes"][route]:
            raise RouteError(f"Stop '{stop}' already exists on route '{route}'")
        new["routes"][route].append(stop)
        self._set_state(new)

    def remove_stop(self, route: str, stop: str) -> None:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist")
        if stop not in new["routes"][route]:
            raise RouteError(f"Stop '{stop}' does not exist on route '{route}'")
        new["routes"][route].remove(stop)
        self._set_state(new)

    def retire_stop(self, stop: str) -> int:
        new = copy.deepcopy(self._state)
        routes_with_stop = [route for route in new["routes"] if stop in new["routes"][route]]
        for route in routes_with_stop:
            new["routes"][route].remove(stop)
        self._set_state(new)
        return len(routes_with_stop)

    def split_route(self, route: str, at_stop: str, new_route: str) -> int:
        new = copy.deepcopy(self._state)
        if route not in new["routes"]:
            raise KeyError(f"Route '{route}' does not exist")
        if new_route in new["routes"]:
            raise RouteError(f"Route '{new_route}' already exists")
        if at_stop not in new["routes"][route]:
            raise RouteError(f"Stop '{at_stop}' does not exist on route '{route}'")

        new_route_stops = new["routes"][route][new["routes"][route].index(at_stop):]
        new["routes"][route] = new["routes"][route][:new["routes"][route].index(at_stop)]
        new["routes"][new_route] = new_route_stops
        new["route_order"].append(new_route)

        self._set_state(new)
        return len(new_route_stops)

    def get_routes(self) -> list[str]:
        return self._state["route_order"]

    def get_stops(self, route: str) -> list[str]:
        if route not in self._state["routes"]:
            raise KeyError(f"Route '{route}' does not exist")
        return self._state["routes"][route]
