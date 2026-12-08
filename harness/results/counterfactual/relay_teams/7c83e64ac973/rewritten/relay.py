class RelayError(Exception):
    pass


class RelayMeet:
    def __init__(self):
        self._teams = {}
        self._team_order = []
        self._runners = {}

    def add_team(self, name: str) -> None:
        if name in self._teams:
            raise RelayError(f"Team '{name}' already exists")
        self._teams[name] = []
        self._team_order.append(name)

    def add_runner(self, team: str, runner: str) -> None:
        if team not in self._teams:
            raise KeyError(f"Team '{team}' does not exist")
        if runner in self._runners:
            raise RelayError(f"Runner '{runner}' already exists")
        self._teams[team].append(runner)
        self._runners[runner] = team

    def remove_runner(self, runner: str) -> None:
        if runner not in self._runners:
            raise KeyError(f"Runner '{runner}' not found")
        team = self._runners[runner]
        self._teams[team].remove(runner)
        del self._runners[runner]

    def move_runner(self, runner: str, team: str) -> None:
        if runner not in self._runners:
            raise KeyError(f"Runner '{runner}' not found")
        if team not in self._teams:
            raise KeyError(f"Team '{team}' does not exist")
        if self._runners[runner] == team:
            raise ValueError(f"Runner '{runner}' is already in team '{team}'")
        self._teams[self._runners[runner]].remove(runner)
        self._teams[team].append(runner)
        self._runners[runner] = team

    def merge_teams(self, source: str, into: str) -> int:
        if source not in self._teams:
            raise KeyError(f"Team '{source}' does not exist")
        if into not in self._teams:
            raise KeyError(f"Team '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge team '{source}' into itself")
        count = len(self._teams[source])
        self._teams[into].extend(self._teams[source])
        for runner in self._teams[source]:
            self._runners[runner] = into
        del self._teams[source]
        self._team_order.remove(source)
        return count

    def withdraw_team(self, name: str) -> int:
        if name not in self._teams:
            raise KeyError(f"Team '{name}' does not exist")
        count = len(self._teams[name])
        for runner in self._teams[name]:
            del self._runners[runner]
        del self._teams[name]
        self._team_order.remove(name)
        return count

    def get_lineup(self, team: str) -> list[str]:
        if team not in self._teams:
            raise KeyError(f"Team '{team}' does not exist")
        return self._teams[team].copy()

    def get_teams(self) -> list[str]:
        return self._team_order.copy()
