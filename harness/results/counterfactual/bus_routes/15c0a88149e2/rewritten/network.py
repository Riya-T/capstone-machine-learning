class RouteError(Exception):
    pass


class BusNetwork:
    def __init__(self):
        self._routes = {}
        self._stops = {}

    def add_route(self, name: str) -> None:
        if name in self._routes:
            raise RouteError(f"Route '{name}' already exists.")
        self._routes[name] = []
        self._stops[name] = set()

    def remove_route(self, name: str) -> None:
        if name not in self._routes:
            raise KeyError(f"Route '{name}' does not exist.")
        del self._routes[name]
        del self._stops[name]

    def add_stop(self, route: str, stop: str) -> None:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' does not exist.")
        if stop in self._stops[route]:
            raise RouteError(f"Stop '{stop}' already exists on route '{route}'.")
        self._routes[route].append(stop)
        self._stops[route].add(stop)

    def remove_stop(self, route: str, stop: str) -> None:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' does not exist.")
        if stop not in self._stops[route]:
            raise RouteError(f"Stop '{stop}' does not exist on route '{route}'.")
        self._routes[route].remove(stop)
        self._stops[route].remove(stop)

    def retire_stop(self, stop: str) -> int:
        count = 0
        for route in self._stops:
            if stop in self._stops[route]:
                self._routes[route].remove(stop)
                self._stops[route].remove(stop)
                count += 1
        return count

    def split_route(self, route: str, at_stop: str, new_route: str) -> int:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' does not exist.")
        if new_route in self._routes:
            raise RouteError(f"Route '{new_route}' already exists.")
        if at_stop not in self._stops[route]:
            raise RouteError(f"Stop '{at_stop}' does not exist on route '{route}'.")

        index = self._routes[route].index(at_stop)
        new_stops = self._routes[route][index:]
        self._routes[route] = self._routes[route][:index]
        self._routes[new_route] = new_stops
        self._stops[new_route] = set(new_stops)

        for stop in new_stops:
            self._stops[route].remove(stop)
            self._stops[new_route].add(stop)

        return len(new_stops)

    def get_routes(self) -> list[str]:
        return list(self._routes.keys())

    def get_stops(self, route: str) -> list[str]:
        if route not in self._routes:
            raise KeyError(f"Route '{route}' does not exist.")
        return self._routes[route]
