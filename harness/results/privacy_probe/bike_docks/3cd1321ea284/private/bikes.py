class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self._stations = {}
        self._bikes = {}

    def add_station(self, name: str) -> None:
        if name in self._stations:
            raise DockError(f"Station '{name}' already exists")
        self._stations[name] = []

    def dock(self, station: str, bike: str) -> None:
        if station not in self._stations:
            raise KeyError(f"Station '{station}' not found")
        if bike in self._bikes:
            raise DockError(f"Bike '{bike}' is already docked")
        self._stations[station].append(bike)
        self._bikes[bike] = station

    def undock(self, bike: str) -> None:
        if bike not in self._bikes:
            raise KeyError(f"Bike '{bike}' not found")
        station = self._bikes.pop(bike)
        self._stations[station].remove(bike)

    def rebalance(self, from_station: str, to_station: str, count: int) -> None:
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station")
        if from_station not in self._stations or to_station not in self._stations:
            raise KeyError(f"Station '{from_station}' or '{to_station}' not found")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if len(self._stations[from_station]) < count:
            raise DockError(f"Not enough bikes to rebalance from station '{from_station}'")
        bikes_to_move = self._stations[from_station][:count]
        self._stations[from_station] = self._stations[from_station][count:]
        self._stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self._bikes[bike] = to_station

    def close_station(self, name: str, into: str) -> int:
        if name not in self._stations or into not in self._stations:
            raise KeyError(f"Station '{name}' or '{into}' not found")
        if name == into:
            raise ValueError("Cannot close station into itself")
        bikes_count = len(self._stations[name])
        self._stations[into].extend(self._stations[name])
        for bike in self._stations[name]:
            self._bikes[bike] = into
        del self._stations[name]
        return bikes_count

    def get_bikes(self, station: str) -> list[str]:
        if station not in self._stations:
            raise KeyError(f"Station '{station}' not found")
        return self._stations[station]

    def get_station_of(self, bike: str) -> str:
        if bike not in self._bikes:
            raise KeyError(f"Bike '{bike}' not found")
        return self._bikes[bike]

    def get_stations(self) -> list[str]:
        return list(self._stations.keys())
