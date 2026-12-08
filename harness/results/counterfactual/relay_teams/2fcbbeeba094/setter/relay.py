import copy
class RelayError(Exception):
    pass


class RelayMeet:
    def __init__(self):
        self._state = {}
        self._state["teams"] = {}
        self._state["team_order"] = []
        self._state["runners"] = {}

    def _set_state(self, new):
        self._state = new

    def add_team(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["teams"]:
            raise RelayError(f"Team '{name}' already exists")
        new["teams"][name] = []
        new["team_order"].append(name)
        self._set_state(new)

    def add_runner(self, team: str, runner: str) -> None:
        new = copy.deepcopy(self._state)
        if team not in new["teams"]:
            raise KeyError(f"Team '{team}' does not exist")
        if runner in new["runners"]:
            raise KeyError(f"Runner '{runner}' is already in a team")
        new["teams"][team].append(runner)
        new["runners"][runner] = team
        self._set_state(new)

    def remove_runner(self, runner: str) -> None:
        new = copy.deepcopy(self._state)
        if runner not in new["runners"]:
            raise KeyError(f"Runner '{runner}' is not in any team")
        team = new["runners"][runner]
        new["teams"][team].remove(runner)
        del new["runners"][runner]
        self._set_state(new)

    def move_runner(self, runner: str, team: str) -> None:
        new = copy.deepcopy(self._state)
        if runner not in new["runners"]:
            raise KeyError(f"Runner '{runner}' is not in any team")
        if team not in new["teams"]:
            raise KeyError(f"Team '{team}' does not exist")
        if runner in new["teams"][team]:
            raise ValueError(f"Runner '{runner}' is already in team '{team}'")
        new["teams"][new["runners"][runner]].remove(runner)
        new["teams"][team].append(runner)
        new["runners"][runner] = team
        self._set_state(new)

    def merge_teams(self, source: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if source not in new["teams"]:
            raise KeyError(f"Team '{source}' does not exist")
        if into not in new["teams"]:
            raise KeyError(f"Team '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge team '{source}' into itself")
        moved_runners = len(new["teams"][source])
        new["teams"][into].extend(new["teams"][source])
        for runner in new["teams"][source]:
            new["runners"][runner] = into
        del new["teams"][source]
        new["team_order"].remove(source)
        self._set_state(new)
        return moved_runners

    def withdraw_team(self, name: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["teams"]:
            raise KeyError(f"Team '{name}' does not exist")
        runners = new["teams"][name]
        del new["teams"][name]
        new["team_order"].remove(name)
        for runner in runners:
            del new["runners"][runner]
        self._set_state(new)
        return len(runners)

    def get_lineup(self, team: str) -> list[str]:
        if team not in self._state["teams"]:
            raise KeyError(f"Team '{team}' does not exist")
        return self._state["teams"][team]

    def get_teams(self) -> list[str]:
        return self._state["team_order"]
