"""Abstract base player definition."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from model.board_representation.board import Board
    from model.board_representation.move import Move
    from model.board_representation.stone import Stone

class Player(ABC):
    """Abstract base class for a Pente player."""


    def __init__(self, name, color: Stone, captured_pairs: int = 0) -> None:
        """Initialize a player with a name, stone color, and captured pairs count."""
        self._name = name
        self._color = color
        self._captured_pairs = captured_pairs

    def get_color(self) -> Stone:
        """Return the stone color assigned to this player."""
        return self._color

    def get_captured_pairs(self) -> int:
        """Return the number of opponent pairs captured by this player."""
        return self._captured_pairs

    def add_captured_pairs(self, count: int) -> None:
        """Add newly captured opponent pairs to this player's total."""
        self._captured_pairs += count

    def reset_captured_pairs(self) -> None:
        """Reset this player's captured pairs count to zero."""
        self._captured_pairs = 0
