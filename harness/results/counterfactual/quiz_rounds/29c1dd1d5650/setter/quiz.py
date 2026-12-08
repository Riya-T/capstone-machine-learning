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
            raise QuizError(f"Round '{name}' is already in use.")
        new["rounds"][name] = []
        self._set_state(new)

    def add_question(self, round_name: str, question: str) -> None:
        new = copy.deepcopy(self._state)
        if round_name not in new["rounds"]:
            raise KeyError(f"Round '{round_name}' is not in use.")
        if question in new["questions"]:
            raise KeyError(f"Question '{question}' is already in use.")
        new["rounds"][round_name].append(question)
        new["questions"][question] = round_name
        self._set_state(new)

    def remove_question(self, question: str) -> None:
        new = copy.deepcopy(self._state)
        if question not in new["questions"]:
            raise KeyError(f"Question '{question}' is not in use.")
        round_name = new["questions"].pop(question)
        new["rounds"][round_name].remove(question)
        self._set_state(new)

    def move_question(self, question: str, to_round: str) -> None:
        new = copy.deepcopy(self._state)
        if question not in new["questions"]:
            raise KeyError(f"Question '{question}' is not in use.")
        if to_round not in new["rounds"]:
            raise KeyError(f"Round '{to_round}' is not in use.")
        if to_round == new["questions"][question]:
            self._set_state(new)
            return
        if question not in new["questions"]:
            raise KeyError(f"Question '{question}' is not in use.")
        round_name = new["questions"].pop(question)
        new["rounds"][round_name].remove(question)
        if to_round not in new["rounds"]:
            raise KeyError(f"Round '{to_round}' is not in use.")
        if question in new["questions"]:
            raise KeyError(f"Question '{question}' is already in use.")
        new["rounds"][to_round].append(question)
        new["questions"][question] = to_round
        self._set_state(new)

    def merge_rounds(self, source: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if source == into:
            raise ValueError("Both rounds are the same.")
        if source not in new["rounds"] or into not in new["rounds"]:
            raise KeyError(f"One or both rounds are not in use.")
        moved_questions = new["rounds"][source]
        new["rounds"][into].extend(moved_questions)
        for question in moved_questions:
            new["questions"][question] = into
        del new["rounds"][source]
        self._set_state(new)
        return len(moved_questions)

    def drop_round(self, name: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["rounds"]:
            raise KeyError(f"Round '{name}' is not in use.")
        questions = new["rounds"].pop(name)
        for question in questions:
            del new["questions"][question]
        self._set_state(new)
        return len(questions)

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self._state["rounds"]:
            raise KeyError(f"Round '{round_name}' is not in use.")
        return self._state["rounds"][round_name]

    def get_rounds(self) -> list[str]:
        return list(self._state["rounds"].keys())
