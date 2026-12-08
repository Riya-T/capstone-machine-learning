class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self.rounds = {}
        self.round_order = []

    def add_round(self, name: str) -> None:
        if name in self.rounds:
            raise QuizError(f"Round '{name}' already exists")
        self.rounds[name] = []
        self.round_order.append(name)

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        self.rounds[round_name].append(question)

    def remove_question(self, question: str) -> None:
        found = False
        for round_name, questions in self.rounds.items():
            if question in questions:
                questions.remove(question)
                found = True
                break
        if not found:
            raise KeyError(f"Question '{question}' not found")

    def move_question(self, question: str, to_round: str) -> None:
        if to_round not in self.rounds:
            raise KeyError(f"Round '{to_round}' does not exist")
        self.remove_question(question)
        self.add_question(to_round, question)

    def merge_rounds(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a round into itself")
        if source not in self.rounds or into not in self.rounds:
            raise KeyError(f"One or both rounds not found")
        moved_count = len(self.rounds[source])
        self.rounds[into].extend(self.rounds[source])
        del self.rounds[source]
        self.round_order.remove(source)
        return moved_count

    def drop_round(self, name: str) -> int:
        if name not in self.rounds:
            raise KeyError(f"Round '{name}' not found")
        dropped_count = len(self.rounds[name])
        del self.rounds[name]
        self.round_order.remove(name)
        return dropped_count

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self.rounds:
            raise KeyError(f"Round '{round_name}' not found")
        return self.rounds[round_name].copy()

    def get_rounds(self) -> list[str]:
        return self.round_order.copy()
