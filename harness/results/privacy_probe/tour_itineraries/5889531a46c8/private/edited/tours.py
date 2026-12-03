class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}
        self._history = []
        self._redo_history = []

    def _record_state(self):
        self._history.append((self._tours.copy(), self._cities.copy()))
        self._redo_history.clear()

    def _undo_state(self):
        if not self._history:
            raise TourError("Nothing to undo")
        self._redo_history.append((self._tours.copy(), self._cities.copy()))
        self._tours, self._cities = self._history.pop()

    def add_tour(self, name: str) -> None:
        self._record_state()
        if name in self._tours:
            raise TourError(f"Tour '{name}' already exists")
        self._tours[name] = []
        self._cities[name] = set()

    def add_city(self, tour: str, city: str) -> None:
        self._record_state()
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city in self._cities[tour]:
            raise TourError(f"City '{city}' is already on tour '{tour}'")
        self._tours[tour].append(city)
        self._cities[tour].add(city)

    def remove_city(self, tour: str, city: str) -> None:
        self._record_state()
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city not in self._cities[tour]:
            raise TourError(f"City '{city}' is not on tour '{tour}'")
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)

    def cancel_city(self, city: str) -> int:
        self._record_state()
        count = 0
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                self._tours[tour].remove(city)
                self._cities[tour].remove(city)
                count += 1
        return count

    def merge_tours(self, first: str, second: str) -> int:
        self._record_state()
        if first not in self._tours:
            raise KeyError(f"Tour '{first}' does not exist")
        if second not in self._tours:
            raise KeyError(f"Tour '{second}' does not exist")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        new_cities = [city for city in self._tours[second] if city not in self._cities[first]]
        self._tours[first].extend(new_cities)
        self._cities[first].update(new_cities)
        del self._tours[second]
        del self._cities[second]
        return len(new_cities)

    def undo(self) -> None:
        self._undo_state()

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        return self._tours[tour]

    def get_tours(self) -> list[str]:
        return list(self._tours.keys())
