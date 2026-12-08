class RelayError(Exception):
    pass


class RelayMeet:
    def __init__(self):
        self.teams = {}
        self.runners = {}

    def add_team(self, name: str) -> None:
        if name in self.teams:
            raise RelayError(f"Team '{name}' already exists.")
        self.teams[name] = []

    def add_runner(self, team: str, runner: str) -> None:
        if team not in self.teams:
            raise KeyError(f"Team '{team}' does not exist.")
        if runner in self.runners:
            raise KeyError(f"Runner '{runner}' is already in a team.")
        self.teams[team].append(runner)
        self.runners[runner] = team

    def remove_runner(self, runner: str) -> None:
        if runner not in self.runners:
            raise KeyError(f"Runner '{runner}' is not in any team.")
        team = self.runners[runner]
        self.teams[team].remove(runner)
        del self.runners[runner]

    def move_runner(self, runner: str, team: str) -> None:
        if runner not in self.runners:
            raise KeyError(f"Runner '{runner}' is not in any team.")
        if team not in self.teams:
            raise KeyError(f"Team '{team}' does not exist.")
        if self.runners[runner] == team:
            raise ValueError(f"Runner '{runner}' is already in team '{team}'.")
        self.teams[self.runners[runner]].remove(runner)
        self.teams[team].append(runner)
        self.runners[runner] = team

    def merge_teams(self, source: str, into: str) -> int:
        if source not in self.teams:
            raise KeyError(f"Team '{source}' does not exist.")
        if into not in self.teams:
            raise KeyError(f"Team '{into}' does not exist.")
        if source == into:
            raise ValueError(f"Cannot merge team '{source}' into itself.")
        moved_runners = len(self.teams[source])
        self.teams[into].extend(self.teams[source])
        for runner in self.teams[source]:
            self.runners[runner] = into
        del self.teams[source]
        return moved_runners

    def withdraw_team(self, name: str) -> int:
        if name not in self.teams:
            raise KeyError(f"Team '{name}' does not exist.")
        removed_runners = len(self.teams[name])
        for runner in self.teams[name]:
            del self.runners[runner]
        del self.teams[name]
        return removed_runners

    def get_lineup(self, team: str) -> list[str]:
        if team not in self.teams:
            raise KeyError(f"Team '{team}' does not exist.")
        return self.teams[team]

    def get_teams(self) -> list[str]:
        return list(self.teams.keys())
