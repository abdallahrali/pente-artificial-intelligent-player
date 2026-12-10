"""Stone representation for board intersections."""

from enum import Enum


class Stone(Enum):
    """Represents the state of a board intersection."""

    EMPTY = 0
    WHITE = 1
    BLACK = 2
