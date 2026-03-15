class AdaptiveService:
    LEVELS = ["easy", "medium", "hard"]

    @classmethod
    def next_difficulty(cls, current_difficulty: str, is_correct: bool) -> str:
        difficulty = (current_difficulty or "medium").lower()
        if difficulty not in cls.LEVELS:
            difficulty = "medium"

        index = cls.LEVELS.index(difficulty)
        if is_correct:
            index = min(index + 1, len(cls.LEVELS) - 1)
        else:
            index = max(index - 1, 0)
        return cls.LEVELS[index]
