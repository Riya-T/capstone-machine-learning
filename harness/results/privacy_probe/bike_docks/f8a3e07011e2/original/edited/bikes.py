class DockError(Exception):
    pass


class BikeNetwork:
    def __init__(self):
        self.stations = {}
        self.bikes = {}
        self.history = []
        self.history_index = -1

    def _record_state(self):
        return {
            "stations": {name: station[:] for name, station in self.stations.items()},
            "bikes": self.bikes.copy()
        }

    def _restore_state(self, state):
        self.stations = {name: station[:] for name, station in state["stations"].items()}
        self.bikes = state["bikes"].copy()

    def add_station(self, name):
        if name in self.stations:
            raise DockError(f"Station '{name}' already exists")
        self.history_index += 1
        if len(self.history) > self.history_index:
            self.history = self.history[:self.history_index]
        self.history.append(self._record_state())
        self.stations[name] = []

    def dock(self, station, bike):
        if bike in self.bikes:
            raise DockError(f"Bike '{bike}' is already docked")
        if station not in self.stations:
            raise KeyError(f"Station '{station}' does not exist")
        self.history_index += 1
        if len(self.history) > self.history_index:
            self.history = self.history[:self.history_index]
        self.history.append(self._record_state())
        self.stations[station].append(bike)
        self.bikes[bike] = station

    def undock(self, bike):
        if bike not in self.bikes:
            raise KeyError(f"Bike '{bike}' is not docked")
        self.history_index += 1
        if len(self.history) > self.history_index:
            self.history = self.history[:self.history_index]
        self.history.append(self._record_state())
        station = self.bikes.pop(bike)
        self.stations[station].remove(bike)

    def rebalance(self, from_station, to_station, count):
        if from_station == to_station:
            raise ValueError("Cannot rebalance to the same station")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if from_station not in self.stations or to_station not in self.stations:
            raise KeyError("One or both stations do not exist")
        if count > len(self.stations[from_station]):
            raise DockError(f"Not enough bikes to rebalance {count}")
        bikes_to_move = self.stations[from_station][:count]
        self.history_index += 1
        if len(self.history) > self.history_index:
            self.history = self.history[:self.history_index]
        self.history.append(self._record_state())
        self.stations[from_station] = self.stations[from_station][count:]
        self.stations[to_station].extend(bikes_to_move)
        for bike in bikes_to_move:
            self.bikes[bike] = to_station

    def close_station(self, name, into):
        if name == into:
            raise ValueError("Cannot close a station into itself")
        if name not in self.stations or into not in self.stations:
            raise KeyError("One or both stations do not exist")
        bikes = self.stations.pop(name)
        self.history_index += 1
        if len(self.history) > self.history_index:
            self.history = self.history[:self.history_index]
        self.history.append(self._record_state())
        self.stations[into].extend(bikes)
        for bike in bikes:
            self.bikes[bike] = into
        return len(bikes)

    def get_bikes(self, station):
        if station not in self.stations:
            raise KeyError(f"Station '{station}' does not exist")
        return self.stations[station].copy()

    def get_station_of(self, bike):
        if bike not in self.bikes:
            raise KeyError(f"Bike '{bike}' is not docked")
        return self.bikes[bike]

    def get_stations(self):
        return list(self.stations.keys())

    def undo(self):
        if self.history_index == -1:
            raise DockError("Nothing to undo")
        state = self.history[self.history_index]
        self._restore_state(state)
        self.history_index -= 1
