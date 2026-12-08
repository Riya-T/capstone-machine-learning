class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self._rounds = {}
        self._questions = {}

    def add_round(self, name: str) -> None:
        if name in self._rounds:
            raise QuizError(f"Round '{name}' already exists")
        self._rounds[name] = []
        self._questions[name] = []

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        self._rounds[round_name].append(question)
        self._questions[question] = round_name

    def remove_question(self, question: str) -> None:
        if question not in self._questions:
            raise KeyError(f"Question '{question}' does not exist")
        round_name = self._questions[question]
        self._rounds[round_name].remove(question)
        del self._questions[question]

    def move_question(self, question: str, to_round: str) -> None:
        if question not in self._questions:
            raise KeyError(f"Question '{question}' does not exist")
        if to_round not in self._rounds:
            raise KeyError(f"Round '{to_round}' does not exist")
        if question in self._rounds[to_round]:
            raise KeyError(f"Question '{question}' is already in round '{to_round}'")
        round_name = self._questions[question]
        self._rounds[round_name].remove(question)
        self._rounds[to_round].append(question)
        self._questions[question] = to_round

    def merge_rounds(self, source: str, into: str) -> int:
        if source not in self._rounds:
            raise KeyError(f"Round '{source}' does not exist")
        if into not in self._rounds:
            raise KeyError(f"Round '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge round '{source}' into itself")
        moved_count = len(self._rounds[source])
        for question in list(self._rounds[source]):
            if question not in self._questions:
                raise KeyError(f"Question '{question}' does not exist")
            if into not in self._rounds:
                raise KeyError(f"Round '{into}' does not exist")
            if question in self._rounds[into]:
                raise KeyError(f"Question '{question}' is already in round '{into}'")
            round_name = self._questions[question]
            self._rounds[round_name].remove(question)
            self._rounds[into].append(question)
            self._questions[question] = into
        del self._rounds[source]
        del self._questions[source]
        return moved_count

    def drop_round(self, name: str) -> int:
        if name not in self._rounds:
            raise KeyError(f"Round '{name}' does not exist")
        dropped_count = len(self._rounds[name])
        for question in list(self._rounds[name]):
            if question not in self._questions:
                raise KeyError(f"Question '{question}' does not exist")
            round_name = self._questions[question]
            self._rounds[round_name].remove(question)
            del self._questions[question]
        del self._rounds[name]
        return dropped_count

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        return self._rounds[round_name]

    def get_rounds(self) -> list[str]:
        return list(self._rounds.keys())
