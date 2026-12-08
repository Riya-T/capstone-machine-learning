class RouteError(Exception):
    pass


class BusNetwork:
    def __init__(self):
        self.routes = {}
        self.route_order = []

    def add_route(self, name: str) -> None:
        if name in self.routes:
            raise RouteError(f"Route '{name}' already exists")
        self.routes[name] = []
        self.route_order.append(name)

    def remove_route(self, name: str) -> None:
        if name not in self.routes:
            raise KeyError(f"Route '{name}' does not exist")
        del self.routes[name]
        self.route_order.remove(name)

    def add_stop(self, route: str, stop: str) -> None:
        if route not in self.routes:
            raise KeyError(f"Route '{route}' does not exist")
        if stop in self.routes[route]:
            raise RouteError(f"Stop '{stop}' already exists on route '{route}'")
        self.routes[route].append(stop)

    def remove_stop(self, route: str, stop: str) -> None:
        if route not in self.routes:
            raise KeyError(f"Route '{route}' does not exist")
        if stop not in self.routes[route]:
            raise RouteError(f"Stop '{stop}' does not exist on route '{route}'")
        self.routes[route].remove(stop)

    def retire_stop(self, stop: str) -> int:
        count = 0
        for route in list(self.routes.keys()):
            if stop in self.routes[route]:
                self.routes[route].remove(stop)
                count += 1
        return count

    def split_route(self, route: str, at_stop: str, new_route: str) -> int:
        if route not in self.routes:
            raise KeyError(f"Route '{route}' does not exist")
        if new_route in self.routes:
            raise RouteError(f"Route '{new_route}' already exists")
        if at_stop not in self.routes[route]:
            raise RouteError(f"Stop '{at_stop}' does not exist on route '{route}'")

        index = self.routes[route].index(at_stop)
        new_stops = self.routes[route][index:]
        self.routes[route] = self.routes[route][:index]
        self.routes[new_route] = new_stops
        self.route_order.append(new_route)

        return len(new_stops)

    def get_routes(self) -> list[str]:
        return self.route_order

    def get_stops(self, route: str) -> list[str]:
        if route not in self.routes:
            raise KeyError(f"Route '{route}' does not exist")
        return self.routes[route]
