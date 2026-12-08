class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self._rounds = {}
        self._questions = {}

    def add_round(self, name: str) -> None:
        if name in self._rounds:
            raise QuizError(f"Round '{name}' is already in use.")
        self._rounds[name] = []

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        if question in self._questions:
            raise KeyError(f"Question '{question}' is already in use.")
        self._rounds[round_name].append(question)
        self._questions[question] = round_name

    def remove_question(self, question: str) -> None:
        if question not in self._questions:
            raise KeyError(f"Question '{question}' is not in use.")
        round_name = self._questions.pop(question)
        self._rounds[round_name].remove(question)

    def move_question(self, question: str, to_round: str) -> None:
        if question not in self._questions:
            raise KeyError(f"Question '{question}' is not in use.")
        if to_round not in self._rounds:
            raise KeyError(f"Round '{to_round}' is not in use.")
        if to_round == self._questions[question]:
            return
        if question not in self._questions:
            raise KeyError(f"Question '{question}' is not in use.")
        round_name = self._questions.pop(question)
        self._rounds[round_name].remove(question)
        if to_round not in self._rounds:
            raise KeyError(f"Round '{to_round}' is not in use.")
        if question in self._questions:
            raise KeyError(f"Question '{question}' is already in use.")
        self._rounds[to_round].append(question)
        self._questions[question] = to_round

    def merge_rounds(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Both rounds are the same.")
        if source not in self._rounds or into not in self._rounds:
            raise KeyError(f"One or both rounds are not in use.")
        moved_questions = self._rounds[source]
        self._rounds[into].extend(moved_questions)
        for question in moved_questions:
            self._questions[question] = into
        del self._rounds[source]
        return len(moved_questions)

    def drop_round(self, name: str) -> int:
        if name not in self._rounds:
            raise KeyError(f"Round '{name}' is not in use.")
        questions = self._rounds.pop(name)
        for question in questions:
            del self._questions[question]
        return len(questions)

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        return self._rounds[round_name]

    def get_rounds(self) -> list[str]:
        return list(self._rounds.keys())
