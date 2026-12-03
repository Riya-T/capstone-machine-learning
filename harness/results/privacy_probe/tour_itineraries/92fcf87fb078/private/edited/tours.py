class TourError(Exception):
    pass


class TourPlanner:
    def __init__(self):
        self._tours = {}
        self._tour_order = []
        self._undo_stack = []

    def add_tour(self, name: str) -> None:
        if name in self._tours:
            raise TourError(f"Tour '{name}' already exists")
        self._undo_stack.append(('add_tour', name, None, None))
        self._tours[name] = []
        self._tour_order.append(name)

    def get_tours(self) -> list[str]:
        return self._tour_order

    def get_cities(self, tour: str) -> list[str]:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        return self._tours[tour]

    def add_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city in self._tours[tour]:
            raise TourError(f"City '{city}' is already on tour '{tour}'")
        self._undo_stack.append(('add_city', tour, city, None))
        self._tours[tour].append(city)

    def remove_city(self, tour: str, city: str) -> None:
        if tour not in self._tours:
            raise KeyError(f"Tour '{tour}' does not exist")
        if city not in self._tours[tour]:
            raise TourError(f"City '{city}' is not on tour '{tour}'")
        city_index = self._tours[tour].index(city)
        self._undo_stack.append(('remove_city', tour, city, city_index))
        self._tours[tour].remove(city)

    def cancel_city(self, city: str) -> int:
        count = 0
        for tour in list(self._tours.keys()):
            if city in self._tours[tour]:
                city_index = self._tours[tour].index(city)
                self._undo_stack.append(('cancel_city', tour, city, city_index))
                self._tours[tour].remove(city)
                count += 1
        return count

    def merge_tours(self, first: str, second: str) -> int:
        if first not in self._tours:
            raise KeyError(f"Tour '{first}' does not exist")
        if second not in self._tours:
            raise KeyError(f"Tour '{second}' does not exist")
        if first == second:
            raise ValueError("Cannot merge a tour with itself")
        new_cities = [city for city in self._tours[second] if city not in self._tours[first]]
        self._undo_stack.append(('merge_tours', first, second, (self._tours[first].copy(), self._tour_order.copy())))
        self._tours[first].extend(new_cities)
        del self._tours[second]
        self._tour_order.remove(second)
        return len(new_cities)

    def undo(self) -> None:
        if not self._undo_stack:
            raise TourError("Nothing to undo")
        operation, *args = self._undo_stack.pop()
        if operation == 'add_tour':
            name = args[0]
            del self._tours[name]
            self._tour_order.remove(name)
        elif operation == 'add_city':
            tour, city = args[0], args[1]
            self._tours[tour].remove(city)
        elif operation == 'remove_city':
            tour, city, index = args[0], args[1], args[2]
            self._tours[tour].insert(index, city)
        elif operation == 'cancel_city':
            tour, city, index = args[0], args[1], args[2]
            self._tours[tour].insert(index, city)
        elif operation == 'merge_tours':
            first, second, (original_first, original_order) = args[0], args[1], args[2]
            self._tours[second] = self._tours[first][len(original_first):]
            self._tours[first] = original_first
            self._tour_order = original_order
