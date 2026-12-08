"""Pente game rules engine."""

from model.board_representation.board import Board
from model.board_representation.move import Move
from model.board_representation.stone import Stone
from model.players.player import Player


class PenteRules:
    """Enforces move legality, captures, and win conditions for Pente."""

    def is_valid_move(self, board: Board, move: Move) -> bool:
        """Check if a move is legal on the given board."""
        pass

    def apply_captures(self, board: Board, move: Move, color: Stone) -> int:
        """Apply captures resulting from a move; returns number of pairs captured."""
        pass

    def check_winner(self, board: Board, player: Player) -> bool:
        """Check if the given player has won the game."""
        pass

    def _check_five_in_row(self, board: Board, player: Player) -> bool:
        """Check if the player has five in a row."""
        pass

    def _check_capture_win(self, player: Player) -> bool:
        """Check if the player has won by capturing enough pairs."""
        pass
