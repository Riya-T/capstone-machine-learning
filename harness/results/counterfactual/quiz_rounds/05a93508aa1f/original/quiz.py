class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self.rounds = {}

    def add_round(self, name: str) -> None:
        if name in self.rounds:
            raise QuizError(f"Round '{name}' is already in use.")
        self.rounds[name] = []

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        self.rounds[round_name].append(question)

    def remove_question(self, question: str) -> None:
        removed = False
        for round_name, questions in self.rounds.items():
            if question in questions:
                questions.remove(question)
                removed = True
                break
        if not removed:
            raise KeyError(f"Question '{question}' not found.")

    def move_question(self, question: str, to_round: str) -> None:
        if question == to_round:
            raise KeyError(f"Cannot move question to the same round it is in.")
        if to_round not in self.rounds:
            raise KeyError(f"Round '{to_round}' is not in use.")
        self.remove_question(question)
        self.add_question(to_round, question)

    def merge_rounds(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a round into itself.")
        if source not in self.rounds or into not in self.rounds:
            raise KeyError(f"One or both rounds are not in use.")
        moved_questions = self.rounds[source]
        self.rounds[into].extend(moved_questions)
        del self.rounds[source]
        return len(moved_questions)

    def drop_round(self, name: str) -> int:
        if name not in self.rounds:
            raise KeyError(f"Round '{name}' is not in use.")
        removed_questions = len(self.rounds[name])
        del self.rounds[name]
        return removed_questions

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' is not in use.")
        return self.rounds[round_name]

    def get_rounds(self) -> list[str]:
        return list(self.rounds.keys())
