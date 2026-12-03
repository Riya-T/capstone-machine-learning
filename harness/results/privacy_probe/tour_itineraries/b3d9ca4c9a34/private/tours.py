class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._cities = {}

    def add_tour(self, name: str) -> None:
        if name in self._tours:
            raise TourError(f"Tour '{name}' already exists")
        self._tours[name] = []
        self._cities[name] = set()

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city in self._cities[tour]:
            raise TourError(f"City '{city}' already on tour '{tour}'")
        self._tours[tour].append(city)
        self._cities[tour].add(city)

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city not in self._cities[tour]:
            raise TourError(f"City '{city}' not on tour '{tour}'")
        self._tours[tour].remove(city)
        self._cities[tour].remove(city)

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self._tours.keys()):
            if city in self._cities[tour]:
                self._tours[tour].remove(city)
                self._cities[tour].remove(city)
                count += 1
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
        del self._tours[second]
        del self._cities[second]
        return added_cities

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' not found")
        return self._tours[tour]

    def get_tours(self) -> list[str]:
        return list(self._tours.keys())
