"""Stone representation for board intersections."""

from enum import Enum


class Stone(Enum):
    """Represents the state of a board intersection."""

    EMPTY = "empty"
    WHITE = "white"
    BLACK = "black"
