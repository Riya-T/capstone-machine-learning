class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self._stations = {}
        self._bikes = {}
        self._undo_stack = []

    def _record_operation(self, operation, *args):
        self._undo_stack.append((operation, args))

    def add_station(self, name):
        if name in self._stations:
            raise DockError(f"Station '{name}' already exists")
        self._stations[name] = []
        self._record_operation('add_station', name)

    def dock(self, station, bike):
        if bike in self._bikes:
            raise DockError(f"Bike '{bike}' is already docked")
        if station not in self._stations:
            raise KeyError(f"Station '{station}' does not exist")
        self._stations[station].append(bike)
        self._bikes[bike] = station
        self._record_operation('dock', station, bike)

    def undock(self, bike):
        if bike not in self._bikes:
            raise KeyError(f"Bike '{bike}' is not docked")
        station = self._bikes.pop(bike)
        self._stations[station].remove(bike)
        self._record_operation('undock', bike, station)

    def rebalance(self, from_station, to_station, count):
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if from_station not in self._stations or to_station not in self._stations:
            raise KeyError("One or both stations do not exist")
        if count > len(self._stations[from_station]):
            raise DockError(f"Not enough bikes to rebalance {count}")
        bikes_to_move = self._stations[from_station][:count]
        self._stations[from_station] = self._stations[from_station][count:]
        self._stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self._bikes[bike] = to_station
        self._record_operation('rebalance', from_station, to_station, count, bikes_to_move)

    def close_station(self, name, into):
        if name == into:
            raise ValueError("Cannot close a station into itself")
        if name not in self._stations or into not in self._stations:
            raise KeyError("One or both stations do not exist")
        bikes = self._stations.pop(name)
        self._stations[into].extend(bikes)
        for bike in bikes:
            self._bikes[bike] = into
        self._record_operation('close_station', name, into, bikes)
        return len(bikes)

    def undo(self):
        if not self._undo_stack:
            raise DockError("Nothing to undo")
        operation, args = self._undo_stack.pop()
        if operation == 'add_station':
            name = args[0]
            del self._stations[name]
        elif operation == 'dock':
            station, bike = args
            self._stations[station].remove(bike)
            del self._bikes[bike]
        elif operation == 'undock':
            bike, station = args
            self._stations[station].append(bike)
            self._bikes[bike] = station
        elif operation == 'rebalance':
            from_station, to_station, count, bikes_to_move = args
            self._stations[from_station].extend(bikes_to_move)
            self._stations[to_station] = self._stations[to_station][len(bikes_to_move):]
            for bike in bikes_to_move:
                self._bikes[bike] = from_station
        elif operation == 'close_station':
            name, into, bikes = args
            self._stations[name] = bikes
            for bike in bikes:
                self._bikes[bike] = name
            self._stations[into] = [bike for bike in self._stations[into] if bike not in bikes]

    def get_bikes(self, station):
        if station not in self._stations:
            raise KeyError(f"Station '{station}' does not exist")
        return self._stations[station].copy()

    def get_station_of(self, bike):
        if bike not in self._bikes:
            raise KeyError(f"Bike '{bike}' is not docked")
        return self._bikes[bike]

    def get_stations(self):
        return list(self._stations.keys())
