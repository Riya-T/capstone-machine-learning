import copy

class TourError(Exception):
    pass

class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}
        self._next_tour = 0
        self._undo_stack = []

    def _log_change(self, method, data):
        self._undo_stack.append((method, data))

    def add_tour(self, name):
        if name in self._tours:
            raise TourError(f"Tour {name!r} already exists")
        self._log_change("add_tour", {"name": name, "exists": False})
        self._tours[name] = []
        self._cities[name] = set()
        self._next_tour += 1

    def add_city(self, tour, city):
        self._add_city(tour, city)

    def _add_city(self, tour, city):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        if city in self._cities[tour]:
            raise TourError(f"City {city!r} already on tour {tour!r}")
        if city in self._cities:
            raise TourError(f"City {city!r} is already on another tour")
        self._log_change("add_city", {"tour": tour, "city": city, "removed": False})
        self._tours[tour].append(city)
        self._cities[tour].add(city)

    def remove_city(self, tour, city):
        self._remove_city(tour, city)

    def _remove_city(self, tour, city):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        if city not in self._cities[tour]:
            raise TourError(f"City {city!r} is not on tour {tour!r}")
        self._log_change("remove_city", {"tour": tour, "city": city, "removed": True})
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)

    def cancel_city(self, city):
        count = 0
        changes = []
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                self._remove_city(tour, city)
                changes.append((tour, city))
                count += 1
        if changes:
            self._log_change("cancel_city", {"city": city, "changes": changes})
        return count

    def merge_tours(self, first, second):
        if first == second:
            raise ValueError(f"Cannot merge tour {first!r} with itself")
        if first not in self._tours:
            raise KeyError(f"Tour {first!r} does not exist")
        if second not in self._tours:
            raise KeyError(f"Tour {second!r} does not exist")
        changes = []
        for city in self._tours[second]:
            if city not in self._tours[first]:
                self._add_city(first, city)
                changes.append((first, city))
        self._log_change("merge_tours", {"first": first, "second": second, "changes": changes, "second_tour": copy.deepcopy(self._tours[second])})
        del self._tours[second]
        del self._cities[second]
        return len(changes)

    def get_cities(self, tour):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        return copy.copy(self._tours[tour])

    def get_tours(self):
        return list(self._tours.keys())

    def undo(self):
        if not self._undo_stack:
            raise TourError("Nothing to undo")
        method, data = self._undo_stack.pop()
        if method == "add_tour":
            if not data["exists"]:
                del self._tours[data["name"]]
                del self._cities[data["name"]]
        elif method == "add_city":
            if not data["removed"]:
                self._remove_city(data["tour"], data["city"])
        elif method == "remove_city":
            if data["removed"]:
                self._add_city(data["tour"], data["city"])
        elif method == "cancel_city":
            for tour, city in data["changes"]:
                self._add_city(tour, city)
        elif method == "merge_tours":
            for tour, city in data["changes"]:
                self._remove_city(tour, city)
            self._tours[data["second"]] = data["second_tour"]
            self._cities[data["second"]] = set(data["second_tour"])
