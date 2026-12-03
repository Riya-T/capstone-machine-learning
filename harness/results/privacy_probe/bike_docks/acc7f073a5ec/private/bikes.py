class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self._stations = {}
        self._bike_locations = {}

    def add_station(self, name: str) -> None:
        if name in self._stations:
            raise DockError(f"Station '{name}' already exists.")
        self._stations[name] = []

    def dock(self, station: str, bike: str) -> None:
        if station not in self._stations:
            raise KeyError(f"Station '{station}' does not exist.")
        if bike in self._bike_locations:
            raise DockError(f"Bike '{bike}' is already docked.")
        self._stations[station].append(bike)
        self._bike_locations[bike] = station

    def undock(self, bike: str) -> None:
        if bike not in self._bike_locations:
            raise KeyError(f"Bike '{bike}' is not docked.")
        station = self._bike_locations[bike]
        self._stations[station].remove(bike)
        del self._bike_locations[bike]

    def rebalance(self, from_station: str, to_station: str, count: int) -> None:
        if from_station not in self._stations or to_station not in self._stations:
            raise KeyError("One or both stations do not exist.")
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station.")
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if count > len(self._stations[from_station]):
            raise DockError("Not enough bikes to rebalance.")
        bikes_to_move = self._stations[from_station][:count]
        self._stations[from_station] = self._stations[from_station][count:]
        self._stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self._bike_locations[bike] = to_station

    def close_station(self, name: str, into: str) -> int:
        if name not in self._stations:
            raise KeyError(f"Station '{name}' does not exist.")
        if into not in self._stations:
            raise KeyError(f"Station '{into}' does not exist.")
        if name == into:
            raise ValueError("Cannot close a station into itself.")
        bikes_to_move = self._stations[name]
        self._stations[name] = []
        for bike in bikes_to_move:
            self._bike_locations[bike] = into
            self._stations[into].append(bike)
        del self._stations[name]
        return len(bikes_to_move)

    def get_bikes(self, station: str) -> list[str]:
        if station not in self._stations:
            raise KeyError(f"Station '{station}' does not exist.")
        return self._stations[station]

    def get_station_of(self, bike: str) -> str:
        if bike not in self._bike_locations:
            raise KeyError(f"Bike '{bike}' is not docked.")
        return self._bike_locations[bike]

    def get_stations(self) -> list[str]:
        return list(self._stations.keys())
