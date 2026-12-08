"""Core Pente game aggregate managing board, players, turns, and snapshots."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from model.board_representation.board import Board
    from model.board_representation.move import Move
    from model.game_management.game_status import GameStatus
    from model.persistence.game_state import GameState
    from model.players.player import Player
    from service.game_rules.pente_rules import PenteRules


class Game:
    """Encapsulates the active Pente match state and turn progression."""

    def __init__(
        self,
        board: Optional[Board] = None,
        current_player: Optional[Player] = None,
        players: Optional[list[Player]] = None,
        rules: Optional[PenteRules] = None,
        game_status: Optional[GameStatus] = None,
    ) -> None:
        """Initialize the game with board, players, rules engine, and status."""
        pass

    def start_game(self) -> None:
        """Initialize or reset the board, captures, and turn state to begin a match."""
        pass

    def make_move(self, move: Move) -> bool:
        """Validate and apply a move, update status, and return whether it succeeded."""
        pass

    def switch_turn(self) -> None:
        """Advance the active turn to the next player."""
        pass

    def get_game_status(self) -> GameStatus:
        """Return the current lifecycle status of the game."""
        pass

    def create_snapshot(self) -> GameState:
        """Capture the current game state into a serializable GameState snapshot."""
        pass

    def restore(self, state: GameState) -> None:
        """Restore the game's board, players, turns, and status from a GameState snapshot."""
        pass
