import copy
class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self._state = {}
        self._state["rounds"] = {}
        self._state["questions"] = {}

    def _set_state(self, new):
        self._state = new

    def add_round(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["rounds"]:
            raise QuizError(f"Round '{name}' already exists")
        new["rounds"][name] = []
        new["questions"][name] = []
        self._set_state(new)

    def add_question(self, round_name: str, question: str) -> None:
        new = copy.deepcopy(self._state)
        if round_name not in new["rounds"]:
            raise KeyError(f"Round '{round_name}' does not exist")
        new["rounds"][round_name].append(question)
        new["questions"][question] = round_name
        self._set_state(new)

    def remove_question(self, question: str) -> None:
        new = copy.deepcopy(self._state)
        if question not in new["questions"]:
            raise KeyError(f"Question '{question}' does not exist")
        round_name = new["questions"][question]
        new["rounds"][round_name].remove(question)
        del new["questions"][question]
        self._set_state(new)

    def move_question(self, question: str, to_round: str) -> None:
        new = copy.deepcopy(self._state)
        if question not in new["questions"]:
            raise KeyError(f"Question '{question}' does not exist")
        if to_round not in new["rounds"]:
            raise KeyError(f"Round '{to_round}' does not exist")
        if question in new["rounds"][to_round]:
            raise KeyError(f"Question '{question}' is already in round '{to_round}'")
        round_name = new["questions"][question]
        new["rounds"][round_name].remove(question)
        new["rounds"][to_round].append(question)
        new["questions"][question] = to_round
        self._set_state(new)

    def merge_rounds(self, source: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if source not in new["rounds"]:
            raise KeyError(f"Round '{source}' does not exist")
        if into not in new["rounds"]:
            raise KeyError(f"Round '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge round '{source}' into itself")
        moved_count = len(new["rounds"][source])
        for question in list(new["rounds"][source]):
            if question not in new["questions"]:
                raise KeyError(f"Question '{question}' does not exist")
            if into not in new["rounds"]:
                raise KeyError(f"Round '{into}' does not exist")
            if question in new["rounds"][into]:
                raise KeyError(f"Question '{question}' is already in round '{into}'")
            round_name = new["questions"][question]
            new["rounds"][round_name].remove(question)
            new["rounds"][into].append(question)
            new["questions"][question] = into
        del new["rounds"][source]
        del new["questions"][source]
        self._set_state(new)
        return moved_count

    def drop_round(self, name: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["rounds"]:
            raise KeyError(f"Round '{name}' does not exist")
        dropped_count = len(new["rounds"][name])
        for question in list(new["rounds"][name]):
            if question not in new["questions"]:
                raise KeyError(f"Question '{question}' does not exist")
            round_name = new["questions"][question]
            new["rounds"][round_name].remove(question)
            del new["questions"][question]
        del new["rounds"][name]
        self._set_state(new)
        return dropped_count

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self._state["rounds"]:
            raise KeyError(f"Round '{round_name}' does not exist")
        return self._state["rounds"][round_name]

    def get_rounds(self) -> list[str]:
        return list(self._state["rounds"].keys())
