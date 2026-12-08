"""Game status enumeration."""

from enum import Enum


class GameStatus(Enum):
    """Represents the lifecycle status of a Pente game."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    WHITE_WINS = "white_wins"
    BLACK_WINS = "black_wins"
    DRAW = "draw"
