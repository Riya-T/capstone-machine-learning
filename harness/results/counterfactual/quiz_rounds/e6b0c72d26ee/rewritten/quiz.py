class QuizError(Exception):
    pass


class Quiz:
    def __init__(self):
        self._rounds = {}
        self._round_order = []

    def add_round(self, name: str) -> None:
        if name in self._rounds:
            raise QuizError(f"Round '{name}' already exists")
        self._rounds[name] = []
        self._round_order.append(name)

    def add_question(self, round_name: str, question: str) -> None:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' does not exist")
        self._rounds[round_name].append(question)

    def remove_question(self, question: str) -> None:
        found = False
        for round_name, questions in self._rounds.items():
            if question in questions:
                questions.remove(question)
                found = True
                break
        if not found:
            raise KeyError(f"Question '{question}' not found")

    def move_question(self, question: str, to_round: str) -> None:
        if to_round not in self._rounds:
            raise KeyError(f"Round '{to_round}' does not exist")
        self.remove_question(question)
        if to_round not in self._rounds:
            raise KeyError(f"Round '{to_round}' does not exist")
        self._rounds[to_round].append(question)

    def merge_rounds(self, source: str, into: str) -> int:
        if source == into:
            raise ValueError("Cannot merge a round into itself")
        if source not in self._rounds or into not in self._rounds:
            raise KeyError(f"One or both rounds not found")
        moved_count = len(self._rounds[source])
        self._rounds[into].extend(self._rounds[source])
        del self._rounds[source]
        self._round_order.remove(source)
        return moved_count

    def drop_round(self, name: str) -> int:
        if name not in self._rounds:
            raise KeyError(f"Round '{name}' not found")
        dropped_count = len(self._rounds[name])
        del self._rounds[name]
        self._round_order.remove(name)
        return dropped_count

    def get_questions(self, round_name: str) -> list[str]:
        if round_name not in self._rounds:
            raise KeyError(f"Round '{round_name}' not found")
        return self._rounds[round_name].copy()

    def get_rounds(self) -> list[str]:
        return self._round_order.copy()
