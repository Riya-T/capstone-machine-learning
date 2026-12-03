import copy

class TourError(Exception):
    pass

class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}
        self._next_tour = 0
        self._history = []

    def _record_state(self):
        self._history.append((copy.deepcopy(self._tours), copy.deepcopy(self._cities)))

    def add_tour(self, name):
        if name in self._tours:
            raise TourError(f"Tour {name!r} already exists")
        self._record_state()
        self._tours[name] = []
        self._cities[name] = set()
        self._next_tour += 1

    def add_city(self, tour, city):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        if city in self._cities[tour]:
            raise TourError(f"City {city!r} already on tour {tour!r}")
        if city in self._cities:
            raise TourError(f"City {city!r} is already on another tour")
        self._record_state()
        self._tours[tour].append(city)
        self._cities[tour].add(city)

    def remove_city(self, tour, city):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        if city not in self._cities[tour]:
            raise TourError(f"City {city!r} is not on tour {tour!r}")
        self._record_state()
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)

    def cancel_city(self, city):
        count = 0
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                if tour not in self._tours:
                    raise KeyError(f'Tour {tour!r} does not exist')
                if city not in self._cities[tour]:
                    raise TourError(f'City {city!r} is not on tour {tour!r}')
                self._tours[tour].remove(city)
                self._cities[tour].remove(city)
                count += 1
        if count > 0:
            self._record_state()
        return count

    def merge_tours(self, first, second):
        if first == second:
            raise ValueError(f"Cannot merge tour {first!r} with itself")
        if first not in self._tours:
            raise KeyError(f"Tour {first!r} does not exist")
        if second not in self._tours:
            raise KeyError(f"Tour {second!r} does not exist")
        count = 0
        for city in self._tours[second]:
            if city not in self._tours[first]:
                if first not in self._tours:
                    raise KeyError(f'Tour {first!r} does not exist')
                if city in self._cities[first]:
                    raise TourError(f'City {city!r} already on tour {first!r}')
                if city in self._cities:
                    raise TourError(f'City {city!r} is already on another tour')
                self._tours[first].append(city)
                self._cities[first].add(city)
                count += 1
        if count > 0:
            self._record_state()
        del self._tours[second]
        del self._cities[second]
        return count

    def undo(self):
        if not self._history:
            raise TourError("Nothing to undo")
        self._tours, self._cities = self._history.pop()

    def get_cities(self, tour):
        if tour not in self._tours:
            raise KeyError(f"Tour {tour!r} does not exist")
        return copy.copy(self._tours[tour])

    def get_tours(self):
        return list(self._tours.keys())
