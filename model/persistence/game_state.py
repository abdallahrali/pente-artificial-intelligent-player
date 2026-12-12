"""Serializable snapshot of a Pente game state."""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from model.board_representation.board import Board
    from model.board_representation.stone import Stone
    from model.game_management.game_status import GameStatus
    from model.players.player import Player


class GameState:
    """Snapshot used for saving and restoring game sessions."""

    def __init__(
        self,
        board: Optional[Board] = None,
        players: Optional[list[Player]] = None,
        current_player_color: Optional[Stone] = None,
        game_status: Optional[GameStatus] = None,
        move_history: Optional[list[dict]] = None,
    ) -> None:
        """Initialize a serializable snapshot of the match state."""
        self.board: Optional[Board]=(
            board.copy()
            if board is not None and hasattr(board,"copy")
            else copy.deepcopy(board)
        )
        self.players: Optional[list[Player]]=copy.deepcopy(players)
        self.current_player_color: Optional[Stone] = current_player_color
        self.game_status: Optional[GameStatus]=game_status
        self.move_history: list[dict] = copy.deepcopy(move_history) if move_history is not None else []
