from collections import namedtuple

class TourError(Exception):
    pass

class TourPlanner:
    def __init__(self):
        self.tours = {}
        self.tour_order = []
        self.history = []

    def add_tour(self, name: str) -> None:
        if name in self.tours:
            raise TourError(f"Tour '{name}' already exists")
        self.tours[name] = []
        self.tour_order.append(name)
        self.history.append(('add_tour', name))

    def get_tours(self) -> list[str]:
        return self.tour_order

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        return self.tours[tour]

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city in self.tours[tour]:
            raise TourError(f"City '{city}' is already on tour '{tour}'")
        self.tours[tour].append(city)
        self.history.append(('add_city', tour, city))

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self.tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city not in self.tours[tour]:
            raise TourError(f"City '{city}' is not on tour '{tour}'")
        index = self.tours[tour].index(city)
        self.tours[tour].remove(city)
        self.history.append(('remove_city', tour, city, index))

    def cancel_city(self, city: str) -> int:
        count = 0
        removed_from = []
        for tour in list(self.tours.keys()):
            if city in self.tours[tour]:
                index = self.tours[tour].index(city)
                self.tours[tour].remove(city)
                removed_from.append((tour, city, index))
                count += 1
        if count > 0:
            self.history.append(('cancel_city', removed_from))
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self.tours:
            raise KeyError(f"Tour '{first}' does not exist")
        if second not in self.tours:
            raise KeyError(f"Tour '{second}' does not exist")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        new_cities = [city for city in self.tours[second] if city not in self.tours[first]]
        self.tours[first].extend(new_cities)
        del self.tours[second]
        self.tour_order.remove(second)
        self.history.append(('merge_tours', first, second, new_cities))
        return len(new_cities)

    def undo(self) -> None:
        if not self.history:
            raise TourError("Nothing to undo")
        action, *args = self.history.pop()
        if action == 'add_tour':
            name = args[0]
            del self.tours[name]
            self.tour_order.remove(name)
        elif action == 'add_city':
            tour, city = args
            self.tours[tour].remove(city)
        elif action == 'remove_city':
            tour, city, index = args
            self.tours[tour].insert(index, city)
        elif action == 'cancel_city':
            removed_from = args[0]
            for tour, city, index in removed_from:
                self.tours[tour].insert(index, city)
        elif action == 'merge_tours':
            first, second, new_cities = args
            self.tours[second] = [city for city in self.tours[first] if city not in new_cities]
            self.tours[first] = [city for city in self.tours[first] if city in new_cities]
            self.tour_order.append(second)
