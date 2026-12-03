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
            raise KeyError(f"Tour '{tour}' does not exist")
        if city in self.cities[tour]:
            raise TourError(f"City '{city}' is already on tour '{tour}'")
        self.tours[tour].append(city)
        self.cities[tour].add(city)

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city not in self.cities[tour]:
            raise TourError(f"City '{city}' is not on tour '{tour}'")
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
        if first not in self.tours:
            raise KeyError(f"Tour '{first}' does not exist")
        if second not in self.tours:
            raise KeyError(f"Tour '{second}' does not exist")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        new_cities = [city for city in self.tours[second] if city not in self.cities[first]]
        self.tours[first].extend(new_cities)
        self.cities[first].update(new_cities)
        del self.tours[second]
        del self.cities[second]
        return len(new_cities)

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        return self.tours[tour]

    def get_tours(self) -> list[str]:
        return list(self.tours.keys())
