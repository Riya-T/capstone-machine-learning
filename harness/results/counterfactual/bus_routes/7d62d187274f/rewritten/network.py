class RouteError(Exception):
    pass


class BusNetwork:
    def __init__(self):
        self._routes = {}
        self._route_order = []

    def add_route(self, name: str) -> None:
        if name in self._routes:
            raise RouteError(f"Route '{name}' already exists")
        self._routes[name] = []
        self._route_order.append(name)

    def remove_route(self, name: str) -> None:
        if name not in self._routes:
            raise KeyError(f"Route '{name}' not found")
        del self._routes[name]
        self._route_order.remove(name)

    def add_stop(self, route: str, stop: str) -> None:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' not found")
        if stop in self._routes[route]:
            raise RouteError(f"Stop '{stop}' already on route '{route}'")
        self._routes[route].append(stop)

    def remove_stop(self, route: str, stop: str) -> None:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' not found")
        if stop not in self._routes[route]:
            raise RouteError(f"Stop '{stop}' not on route '{route}'")
        self._routes[route].remove(stop)

    def retire_stop(self, stop: str) -> int:
        count = 0
        for route in list(self._routes):
            if stop in self._routes[route]:
                self._routes[route].remove(stop)
                count += 1
        return count

    def split_route(self, route: str, at_stop: str, new_route: str) -> int:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' not found")
        if new_route in self._routes:
            raise RouteError(f"Route '{new_route}' already exists")
        if at_stop not in self._routes[route]:
            raise RouteError(f"Stop '{at_stop}' not on route '{route}'")

        index = self._routes[route].index(at_stop)
        new_stops = self._routes[route][index:]
        self._routes[route] = self._routes[route][:index]
        self._routes[new_route] = new_stops
        self._route_order.append(new_route)
        return len(new_stops)

    def get_routes(self) -> list[str]:
        return self._route_order

    def get_stops(self, route: str) -> list[str]:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' not found")
        return self._routes[route]
