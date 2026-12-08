class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self.rounds = {}
        self.questions = {}

    def add_round(self, name: str) -> None:
        if name in self.rounds:
            raise QuizError(f"Round '{name}' already exists")
        self.rounds[name] = []
        self.questions[name] = []

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        self.rounds[round_name].append(question)
        self.questions[question] = round_name

    def remove_question(self, question: str) -> None:
        if question not in self.questions:
            raise KeyError(f"Question '{question}' does not exist")
        round_name = self.questions[question]
        self.rounds[round_name].remove(question)
        del self.questions[question]

    def move_question(self, question: str, to_round: str) -> None:
        if question not in self.questions:
            raise KeyError(f"Question '{question}' does not exist")
        if to_round not in self.rounds:
            raise KeyError(f"Round '{to_round}' does not exist")
        if question in self.rounds[to_round]:
            raise KeyError(f"Question '{question}' is already in round '{to_round}'")
        round_name = self.questions[question]
        self.rounds[round_name].remove(question)
        self.rounds[to_round].append(question)
        self.questions[question] = to_round

    def merge_rounds(self, source: str, into: str) -> int:
        if source not in self.rounds:
            raise KeyError(f"Round '{source}' does not exist")
        if into not in self.rounds:
            raise KeyError(f"Round '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge round '{source}' into itself")
        moved_count = len(self.rounds[source])
        for question in list(self.rounds[source]):
            self.move_question(question, into)
        del self.rounds[source]
        del self.questions[source]
        return moved_count

    def drop_round(self, name: str) -> int:
        if name not in self.rounds:
            raise KeyError(f"Round '{name}' does not exist")
        dropped_count = len(self.rounds[name])
        for question in list(self.rounds[name]):
            self.remove_question(question)
        del self.rounds[name]
        return dropped_count

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        return self.rounds[round_name]

    def get_rounds(self) -> list[str]:
        return list(self.rounds.keys())
