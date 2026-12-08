class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self.rounds = {}
        self.questions = {}

    def add_round(self, name: str) -> None:
        if name in self.rounds:
            raise QuizError(f"Round '{name}' is already in use.")
        self.rounds[name] = []

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        if question in self.questions:
            raise KeyError(f"Question '{question}' is already in use.")
        self.rounds[round_name].append(question)
        self.questions[question] = round_name

    def remove_question(self, question: str) -> None:
        if question not in self.questions:
            raise KeyError(f"Question '{question}' is not in use.")
        round_name = self.questions.pop(question)
        self.rounds[round_name].remove(question)

    def move_question(self, question: str, to_round: str) -> None:
        if question not in self.questions:
            raise KeyError(f"Question '{question}' is not in use.")
        if to_round not in self.rounds:
            raise KeyError(f"Round '{to_round}' is not in use.")
        if to_round == self.questions[question]:
            return
        self.remove_question(question)
        self.add_question(to_round, question)

    def merge_rounds(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Both rounds are the same.")
        if source not in self.rounds or into not in self.rounds:
            raise KeyError(f"One or both rounds are not in use.")
        moved_questions = self.rounds[source]
        self.rounds[into].extend(moved_questions)
        for question in moved_questions:
            self.questions[question] = into
        del self.rounds[source]
        return len(moved_questions)

    def drop_round(self, name: str) -> int:
        if name not in self.rounds:
            raise KeyError(f"Round '{name}' is not in use.")
        questions = self.rounds.pop(name)
        for question in questions:
            del self.questions[question]
        return len(questions)

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        return self.rounds[round_name]

    def get_rounds(self) -> list[str]:
        return list(self.rounds.keys())
