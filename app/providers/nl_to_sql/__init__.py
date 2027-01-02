from typing import Protocol


class SQLGenerator(Protocol):
    def generate(self, question: str) -> str:
        """Return SQL text for review without running it."""
        ...
