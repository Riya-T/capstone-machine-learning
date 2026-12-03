class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self.stations = {}
        self.bikes = {}
        self.history = []

    def add_station(self, name: str) -> None:
        if name in self.stations:
            raise DockError(f"Station '{name}' already exists")
        self.history.append(('add_station', name, None))
        self.stations[name] = []

    def dock(self, station: str, bike: str) -> None:
        if station not in self.stations:
            raise KeyError(f"Station '{station}' not found")
        if bike in self.bikes:
            raise DockError(f"Bike '{bike}' is already docked")
        self.history.append(('dock', station, bike))
        self.stations[station].append(bike)
        self.bikes[bike] = station

    def undock(self, bike: str) -> None:
        if bike not in self.bikes:
            raise KeyError(f"Bike '{bike}' not found")
        station = self.bikes.pop(bike)
        self.history.append(('undock', station, bike))
        self.stations[station].remove(bike)

    def rebalance(self, from_station: str, to_station: str, count: int) -> None:
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station")
        if from_station not in self.stations or to_station not in self.stations:
            raise KeyError(f"Station '{from_station}' or '{to_station}' not found")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if len(self.stations[from_station]) < count:
            raise DockError(f"Not enough bikes to rebalance from station '{from_station}'")
        bikes_to_move = self.stations[from_station][:count]
        self.stations[from_station] = self.stations[from_station][count:]
        self.stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self.bikes[bike] = to_station
        self.history.append(('rebalance', from_station, to_station, count, bikes_to_move))

    def close_station(self, name: str, into: str) -> int:
        if name not in self.stations or into not in self.stations:
            raise KeyError(f"Station '{name}' or '{into}' not found")
        if name == into:
            raise ValueError("Cannot close station into itself")
        bikes_count = len(self.stations[name])
        self.stations[into].extend(self.stations[name])
        for bike in self.stations[name]:
            self.bikes[bike] = into
        del self.stations[name]
        self.history.append(('close_station', name, into, bikes_count))
        return bikes_count

    def undo(self) -> None:
        if not self.history:
            raise DockError("Nothing to undo")
        action, *args = self.history.pop()
        if action == 'add_station':
            name = args[0]
            del self.stations[name]
        elif action == 'dock':
            station, bike = args
            self.stations[station].remove(bike)
            del self.bikes[bike]
        elif action == 'undock':
            station, bike = args
            self.stations[station].append(bike)
            self.bikes[bike] = station
        elif action == 'rebalance':
            from_station, to_station, count, bikes_to_move = args
            self.stations[from_station][:count] = bikes_to_move
            for bike in bikes_to_move:
                self.bikes[bike] = from_station
            self.stations[to_station] = self.stations[to_station][count:]
        elif action == 'close_station':
            name, into, bikes_count = args
            self.stations[name] = self.stations[into][-bikes_count:]
            self.stations[into] = self.stations[into][:-bikes_count]
            for bike in self.stations[name]:
                self.bikes[bike] = name

    def get_bikes(self, station: str) -> list[str]:
        if station not in self.stations:
            raise KeyError(f"Station '{station}' not found")
        return self.stations[station]

    def get_station_of(self, bike: str) -> str:
        if bike not in self.bikes:
            raise KeyError(f"Bike '{bike}' not found")
        return self.bikes[bike]

    def get_stations(self) -> list[str]:
        return list(self.stations.keys())
