class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self.tours = {}
        self.cities = {}

    def add_tour(self, name: str) -> None:
        if name in self.tours:
            raise TourError(f"Tour '{name}' already exists")
        self.tours[name] = []
        self.cities[name] = set()

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city in self.cities[tour]:
            raise TourError(f"City '{city}' already on tour '{tour}'")
        self.tours[tour].append(city)
        self.cities[tour].add(city)

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        if city not in self.cities[tour]:
            raise TourError(f"City '{city}' not on tour '{tour}'")
        self.tours[tour].remove(city)
        self.cities[tour].remove(city)

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self.tours.keys()):
            if city in self.cities[tour]:
                self.tours[tour].remove(city)
                self.cities[tour].remove(city)
                count += 1
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self.tours or second not in self.tours:
            raise KeyError(f"Tour '{first}' or '{second}' not found")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        added_cities = 0
        for city in self.tours[second]:
            if city not in self.cities[first]:
                self.tours[first].append(city)
                self.cities[first].add(city)
                added_cities += 1
        del self.tours[second]
        del self.cities[second]
        return added_cities

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' not found")
        return self.tours[tour]

    def get_tours(self) -> list[str]:
        return list(self.tours.keys())
