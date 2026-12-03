class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}
        self._history = []

    def add_tour(self, name: str) -> None:
        if name in self._tours:
            raise TourError(f"Tour '{name}' already exists")
        self._tours[name] = []
        self._cities[name] = set()
        self._history.append(('add_tour', name, None))

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city in self._cities[tour]:
            raise TourError(f"City '{city}' already on tour '{tour}'")
        self._tours[tour].append(city)
        self._cities[tour].add(city)
        self._history.append(('add_city', tour, city))

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city not in self._cities[tour]:
            raise TourError(f"City '{city}' not on tour '{tour}'")
        index = self._tours[tour].index(city)
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)
        self._history.append(('remove_city', tour, (city, index)))

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                index = self._tours[tour].index(city)
                self._tours[tour].remove(city)
                self._cities[tour].remove(city)
                count += 1
                self._history.append(('cancel_city', tour, (city, index)))
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self._tours or second not in self._tours:
            raise KeyError(f"Tour '{first}' or '{second}' not found")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        added_cities = 0
        for city in self._tours[second]:
            if city not in self._cities[first]:
                self._tours[first].append(city)
                self._cities[first].add(city)
                added_cities += 1
                self._history.append(('merge_tours', (first, second), city))
        del self._tours[second]
        del self._cities[second]
        self._history.append(('merge_tours', (first, second), None))
        return added_cities

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        return self._tours[tour]

    def get_tours(self) -> list[str]:
        return list(self._tours.keys())

    def undo(self) -> None:
        if not self._history:
            raise TourError("Nothing to undo")
        action, *args = self._history.pop()
        if action == 'add_tour':
            name = args[0]
            del self._tours[name]
            del self._cities[name]
        elif action == 'add_city':
            tour, city = args
            self._tours[tour].remove(city)
            self._cities[tour].remove(city)
        elif action == 'remove_city':
            tour, (city, index) = args
            self._tours[tour].insert(index, city)
            self._cities[tour].add(city)
        elif action == 'cancel_city':
            tour, (city, index) = args
            self._tours[tour].insert(index, city)
            self._cities[tour].add(city)
        elif action == 'merge_tours':
            first, second = args[0]
            city = args[1]
            if city is None:
                self._tours[second] = []
                self._cities[second] = set()
            else:
                self._tours[first].remove(city)
                self._cities[first].remove(city)
                self._tours[second].append(city)
                self._cities[second].add(city)
