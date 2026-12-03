class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self.stations = {}
        self.bike_locations = {}
        self.history = []  # Stack to keep track of operations

    def _record_operation(self, action, *args, **kwargs):
        self.history.append((action, args, kwargs))

    def undo(self) -> None:
        if not self.history:
            raise DockError("Nothing to undo.")
        action, args, kwargs = self.history.pop()
        if action == "add_station":
            self._undo_add_station(*args, **kwargs)
        elif action == "dock":
            self._undo_dock(*args, **kwargs)
        elif action == "undock":
            self._undo_undock(*args, **kwargs)
        elif action == "rebalance":
            self._undo_rebalance(*args, **kwargs)
        elif action == "close_station":
            self._undo_close_station(*args, **kwargs)
        # Add more cases here if new methods are added

    def _undo_add_station(self, name: str):
        del self.stations[name]

    def _undo_dock(self, station: str, bike: str):
        self.stations[station].remove(bike)
        del self.bike_locations[bike]

    def _undo_undock(self, bike: str):
        station = self.bike_locations[bike]
        self.stations[station].insert(0, bike)  # Put the bike back at its old position

    def _undo_rebalance(self, from_station: str, to_station: str, count: int, bikes_to_move: list[str]):
        self.stations[to_station] = self.stations[to_station][count:]
        self.stations[from_station] = bikes_to_move + self.stations[from_station]
        for bike in bikes_to_move:
            self.bike_locations[bike] = from_station

    def _undo_close_station(self, name: str, into: str, bikes_to_move: list[str]):
        self.stations[name] = bikes_to_move
        for bike in bikes_to_move:
            self.bike_locations[bike] = name
        self.stations[into] = [bike for bike in self.stations[into] if bike not in bikes_to_move]

    def add_station(self, name: str) -> None:
        if name in self.stations:
            raise DockError(f"Station '{name}' already exists.")
        self._record_operation("add_station", name)
        self.stations[name] = []

    def dock(self, station: str, bike: str) -> None:
        if station not in self.stations:
            raise KeyError(f"Station '{station}' does not exist.")
        if bike in self.bike_locations:
            raise DockError(f"Bike '{bike}' is already docked.")
        self._record_operation("dock", station, bike)
        self.stations[station].append(bike)
        self.bike_locations[bike] = station

    def undock(self, bike: str) -> None:
        if bike not in self.bike_locations:
            raise KeyError(f"Bike '{bike}' is not docked.")
        station = self.bike_locations[bike]
        self._record_operation("undock", bike)
        self.stations[station].remove(bike)
        del self.bike_locations[bike]

    def rebalance(self, from_station: str, to_station: str, count: int) -> None:
        if from_station not in self.stations or to_station not in self.stations:
            raise KeyError("One or both stations do not exist.")
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station.")
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if count > len(self.stations[from_station]):
            raise DockError("Not enough bikes to rebalance.")
        bikes_to_move = self.stations[from_station][:count]
        self._record_operation("rebalance", from_station, to_station, count, bikes_to_move=bikes_to_move)
        self.stations[from_station] = self.stations[from_station][count:]
        self.stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self.bike_locations[bike] = to_station

    def close_station(self, name: str, into: str) -> int:
        if name not in self.stations:
            raise KeyError(f"Station '{name}' does not exist.")
        if into not in self.stations:
            raise KeyError(f"Station '{into}' does not exist.")
        if name == into:
            raise ValueError("Cannot close a station into itself.")
        bikes_to_move = self.stations[name]
        self._record_operation("close_station", name, into, bikes_to_move=bikes_to_move)
        self.stations[name] = []
        for bike in bikes_to_move:
            self.bike_locations[bike] = into
            self.stations[into].append(bike)
        del self.stations[name]
        return len(bikes_to_move)

    def get_bikes(self, station: str) -> list[str]:
        if station not in self.stations:
            raise KeyError(f"Station '{station}' does not exist.")
        return self.stations[station]

    def get_station_of(self, bike: str) -> str:
        if bike not in self.bike_locations:
            raise KeyError(f"Bike '{bike}' is not docked.")
        return self.bike_locations[bike]

    def get_stations(self) -> list[str]:
        return list(self.stations.keys())
