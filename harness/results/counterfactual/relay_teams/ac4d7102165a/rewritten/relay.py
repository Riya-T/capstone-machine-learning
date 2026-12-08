class RelayError(Exception):
    pass


class RelayMeet:
    def __init__(self):
        self._teams = {}
        self._runners = {}

    def add_team(self, name: str) -> None:
        if name in self._teams:
            raise RelayError(f"Team '{name}' already exists")
        self._teams[name] = []

    def add_runner(self, team: str, runner: str) -> None:
        if team not in self._teams:
            raise KeyError(f"Team '{team}' not found")
        if runner in self._runners:
            raise KeyError(f"Runner '{runner}' already exists")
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
            raise KeyError(f"Team '{team}' not found")
        if self._runners[runner] == team:
            raise ValueError(f"Runner '{runner}' is already in team '{team}'")
        self._teams[self._runners[runner]].remove(runner)
        self._teams[team].append(runner)
        self._runners[runner] = team

    def merge_teams(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError(f"Cannot merge team '{source}' into itself")
        if source not in self._teams:
            raise KeyError(f"Team '{source}' not found")
        if into not in self._teams:
            raise KeyError(f"Team '{into}' not found")
        moved_runners = len(self._teams[source])
        self._teams[into].extend(self._teams[source])
        for runner in self._teams[source]:
            self._runners[runner] = into
        del self._teams[source]
        return moved_runners

    def withdraw_team(self, name: str) -> int:
        if name not in self._teams:
            raise KeyError(f"Team '{name}' not found")
        removed_runners = len(self._teams[name])
        for runner in self._teams[name]:
            del self._runners[runner]
        del self._teams[name]
        return removed_runners

    def get_lineup(self, team: str) -> list[str]:
        if team not in self._teams:
            raise KeyError(f"Team '{team}' not found")
        return self._teams[team].copy()

    def get_teams(self) -> list[str]:
        return list(self._teams.keys())
