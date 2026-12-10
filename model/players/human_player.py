"""Human player implementation."""

from __future__ import annotations
from typing import TYPE_CHECKING, Optional
from model.players.player import Player
from model.game_management.game import Game

if TYPE_CHECKING:
    from model.board_representation.board import Board
    from model.board_representation.move import Move
    from model.board_representation.stone import Stone


class HumanPlayer(Player):
    """Represents a human-controlled Pente player."""

    def __init__(self, name, color: Stone, captured_pairs: int = 0) -> None:
        """Initialize a human player."""
        super().__init__(name, color, captured_pairs)

    def make_move(self, board: Board) -> Optional[Move]:
        """Return None since human moves are supplied directly by the GUI controller."""
        return None

