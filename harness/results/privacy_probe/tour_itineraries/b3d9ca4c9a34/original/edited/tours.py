class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self.tours = {}
        self.cities = {}
        self.history = []
        self.future = []

    def _record_state(self):
        return (self.tours.copy(), self.cities.copy())

    def _restore_state(self, state):
        self.tours, self.cities = state

    def add_tour(self, name: str) -> None:
        if name in self.tours:
            raise TourError(f"Tour '{name}' already exists")
        state_before = self._record_state()
        self.tours[name] = []
        self.cities[name] = set()
        self.history.append((self.add_tour, (name,), state_before, self._record_state()))

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city in self.cities[tour]:
            raise TourError(f"City '{city}' already on tour '{tour}'")
        state_before = self._record_state()
        self.tours[tour].append(city)
        self.cities[tour].add(city)
        self.history.append((self.add_city, (tour, city), state_before, self._record_state()))

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city not in self.cities[tour]:
            raise TourError(f"City '{city}' not on tour '{tour}'")
        state_before = self._record_state()
        self.tours[tour].remove(city)
        self.cities[tour].remove(city)
        self.history.append((self.remove_city, (tour, city), state_before, self._record_state()))

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self.tours.keys()):
            if city in self.cities[tour]:
                self.tours[tour].remove(city)
                self.cities[tour].remove(city)
                count += 1
        if count > 0:
            state_before = self._record_state()
            self.history.append((self.cancel_city, (city,), state_before, self._record_state()))
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self.tours or second not in self.tours:
            raise KeyError(f"Tour '{first}' or '{second}' not found")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        state_before = self._record_state()
        added_cities = 0
        for city in self.tours[second]:
            if city not in self.cities[first]:
                self.tours[first].append(city)
                self.cities[first].add(city)
                added_cities += 1
        del self.tours[second]
        del self.cities[second]
        self.history.append((self.merge_tours, (first, second), state_before, self._record_state()))
        return added_cities

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        return self.tours[tour]

    def get_tours(self) -> list[str]:
        return list(self.tours.keys())

    def undo(self) -> None:
        if not self.history:
            raise TourError("Nothing to undo")
        operation, args, state_before, state_after = self.history.pop()
        self._restore_state(state_before)
        self.future.append((operation, args, state_after, state_before))
