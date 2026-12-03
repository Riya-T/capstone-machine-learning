class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self.tours = {}
        self.cities = {}
        self.history = []

    def add_tour(self, name: str) -> None:
        if name in self.tours:
            raise TourError(f"Tour '{name}' already exists")
        self.tours[name] = []
        self.cities[name] = set()
        self.history.append(('add_tour', name, None))

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city in self.cities[tour]:
            raise TourError(f"City '{city}' is already on tour '{tour}'")
        current_tour = self.tours[tour].copy()
        current_cities = self.cities[tour].copy()
        self.tours[tour].append(city)
        self.cities[tour].add(city)
        self.history.append(('add_city', tour, city, current_tour, current_cities))

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city not in self.cities[tour]:
            raise TourError(f"City '{city}' is not on tour '{tour}'")
        current_tour = self.tours[tour].copy()
        current_cities = self.cities[tour].copy()
        self.tours[tour].remove(city)
        self.cities[tour].remove(city)
        self.history.append(('remove_city', tour, city, current_tour, current_cities))

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self.tours.keys()):
            if city in self.cities[tour]:
                self.tours[tour].remove(city)
                self.cities[tour].remove(city)
                count += 1
        if count > 0:
            self.history.append(('cancel_city', city, count))
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self.tours:
            raise KeyError(f"Tour '{first}' does not exist")
        if second not in self.tours:
            raise KeyError(f"Tour '{second}' does not exist")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        new_cities = [city for city in self.tours[second] if city not in self.cities[first]]
        current_first_tour = self.tours[first].copy()
        current_second_tour = self.tours[second].copy()
        current_first_cities = self.cities[first].copy()
        current_second_cities = self.cities[second].copy()
        self.tours[first].extend(new_cities)
        self.cities[first].update(new_cities)
        del self.tours[second]
        del self.cities[second]
        self.history.append(('merge_tours', first, second, new_cities, current_first_tour, current_second_tour, current_first_cities, current_second_cities))
        return len(new_cities)

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        return self.tours[tour]

    def get_tours(self) -> list[str]:
        return list(self.tours.keys())

    def undo(self) -> None:
        if not self.history:
            raise TourError("Nothing to undo")
        action = self.history.pop()
        match action:
            case ('add_tour', name, _):
                del self.tours[name]
                del self.cities[name]
            case ('add_city', tour, city, current_tour, current_cities):
                self.tours[tour] = current_tour
                self.cities[tour] = current_cities
            case ('remove_city', tour, city, current_tour, current_cities):
                self.tours[tour] = current_tour
                self.cities[tour] = current_cities
            case ('cancel_city', city, count):
                for _ in range(count):
                    tour = next(tour for tour in self.tours if city in self.cities[tour])
                    self.tours[tour].append(city)
                    self.cities[tour].add(city)
            case ('merge_tours', first, second, new_cities, current_first_tour, current_second_tour, current_first_cities, current_second_cities):
                self.tours[first] = current_first_tour
                self.tours[second] = current_second_tour
                self.cities[first] = current_first_cities
                self.cities[second] = current_second_cities
            case _:
                raise TourError("Unknown action")
