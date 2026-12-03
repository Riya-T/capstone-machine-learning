import copy


class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}
        self._next_tour = 0
        self._undo_stack = []

    def add_tour(self, name):
        if name in self._tours:
            raise TourError(f"Tour {name!r} already exists")
        self._undo_stack.append(('add_tour', name))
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
        self._undo_stack.append(('add_city', tour, city))
        self._tours[tour].append(city)
        self._cities[tour].add(city)

    def remove_city(self, tour, city):
        self._remove_city(tour, city)

    def _remove_city(self, tour, city):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        if city not in self._cities[tour]:
            raise TourError(f"City {city!r} is not on tour {tour!r}")
        self._undo_stack.append(('remove_city', tour, city, copy.copy(self._tours[tour])))
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)

    def cancel_city(self, city):
        count = 0
        cities_on_tours = []
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                cities_on_tours.append((tour, city))
                self.remove_city(tour, city)
                count += 1
        if count > 0:
            self._undo_stack.append(('cancel_city', cities_on_tours))
        return count

    def merge_tours(self, first, second):
        if first == second:
            raise ValueError(f"Cannot merge tour {first!r} with itself")
        if first not in self._tours:
            raise KeyError(f"Tour {first!r} does not exist")
        if second not in self._tours:
            raise KeyError(f"Tour {second!r} does not exist")
        count = 0
        cities_added = []
        for city in self._tours[second]:
            if city not in self._tours[first]:
                cities_added.append(city)
                self.add_city(first, city)
                count += 1
        self._undo_stack.append(('merge_tours', first, second, cities_added))
        del self._tours[second]
        del self._cities[second]
        return count

    def get_cities(self, tour):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        return copy.copy(self._tours[tour])

    def get_tours(self):
        return list(self._tours.keys())

    def undo(self) -> None:
        if not self._undo_stack:
            raise TourError("Nothing to undo")
        action = self._undo_stack.pop()
        if action[0] == 'add_tour':
            name = action[1]
            del self._tours[name]
            del self._cities[name]
        elif action[0] == 'add_city':
            tour, city = action[1], action[2]
            self._remove_city(tour, city)
        elif action[0] == 'remove_city':
            tour, city, tour_before = action[1], action[2], action[3]
            self._tours[tour] = tour_before
            self._cities[tour].add(city)
        elif action[0] == 'cancel_city':
            cities_on_tours = action[1]
            for tour, city in cities_on_tours:
                self.add_city(tour, city)
        elif action[0] == 'merge_tours':
            first, second, cities_added = action[1], action[2], action[3]
            self._tours[second] = []
            self._cities[second] = set()
            for city in cities_added:
                self._remove_city(first, city)
            self._tours[second] = copy.copy(self._tours[first])
            self._cities[second] = copy.copy(self._cities[first])
