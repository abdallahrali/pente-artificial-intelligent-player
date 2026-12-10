"""Core Pente game aggregate managing board, players, turns, and snapshots."""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Optional

from model.board_representation.board import Board
from model.board_representation.stone import Stone
from model.game_management.game_status import GameStatus
from model.persistence.game_state import GameState
from service.game_rules.pente_rules import PenteRules

if TYPE_CHECKING:
    from model.board_representation.move import Move
    from model.players.player import Player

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

        self.board: Board = board if board != None else Board()
        self.players: list[Player] = players if players != None else []
        self.current_player: Optional[Player] = current_player
        self.rules: PenteRules = rules if rules != None else PenteRules()
        self.game_status: GameStatus = (game_status if game_status != None else GameStatus.NOT_STARTED)


    def start_game(self) -> None:
        """Initialize or reset the board, captures, and turn state to begin a match."""

        board_size = getattr(self.board, "_size", 19)
        self.board = Board(size=board_size)
        for player in self.players:
            player.reset_captured_pairs()

        black_player = next(
            (p for p in self.players if p.get_color() == Stone.BLACK),
            None,
        )
        if black_player is not None:
            self.current_player = black_player
        else:
            self.current_player = self.players[0] if self.players else None

        self.game_status = GameStatus.IN_PROGRESS

    def make_move(self, move: Move) -> bool:
        """Validate and apply a move, update status, and return whether it succeeded."""

        if (self.game_status != GameStatus.IN_PROGRESS or self.current_player is None or move is None):
            return False

        if not self.rules.is_valid_move(self.board, move):
            return False

        player_color = self.current_player.get_color()
        self.board.place_stone(move, player_color)

        captured_pairs = self.rules.apply_captures(self.board, move, player_color) or 0
        if captured_pairs > 0:
            self.current_player.add_captured_pairs(captured_pairs)

        if self.rules.check_winner(self.board, self.current_player):
            self.game_status = (
                GameStatus.WHITE_WINS
                if player_color == Stone.WHITE
                else GameStatus.BLACK_WINS
            )
            return True

        if self._is_board_full():
            self.game_status = GameStatus.DRAW
            return True

        self.switch_turn()
        return True

    def switch_turn(self) -> None:
        """Advance the active turn to the next player."""

        if not self.players:
            self.current_player = None
            return

        if self.current_player not in self.players:
            self.current_player = self.players[0]
            return

        current_index = self.players.index(self.current_player)
        self.current_player = self.players[(current_index + 1) % len(self.players)]

    def get_game_status(self) -> GameStatus:
        """Return the current lifecycle status of the game."""

        return self.game_status

    def create_snapshot(self) -> GameState:
        """Capture the current game state into a serializable GameState snapshot."""

        current_color = (
            self.current_player.get_color()
            if self.current_player is not None
            else None
        )
        return GameState(
            board=self.board,
            players=self.players,
            current_player_color=current_color,
            game_status=self.game_status,
        )

    def restore(self, state: GameState) -> None:
        """Restore the game's board, players, turns, and status from a GameState snapshot."""

        if state is None:
            raise ValueError("Cannot restore from an empty GameState")

        if state.board is not None:
            copied_board = state.board.copy() if hasattr(state.board, "copy") else None
            self.board = (
                copied_board if copied_board is not None else copy.deepcopy(state.board)
            )
        else:
            self.board = Board()

        self.players = copy.deepcopy(state.players) if state.players is not None else []
        self.game_status = (
            state.game_status
            if state.game_status is not None
            else GameStatus.NOT_STARTED
        )

        self.current_player = next(
            (
                player
                for player in self.players
                if player.get_color() == state.current_player_color
            ),
            self.players[0] if self.players else None,
        )

    def _is_board_full(self) -> bool:
        """Return True when every intersection on the board is occupied."""
        
        size = getattr(self.board, "_size", 19)
        for row in range(size):
            for col in range(size):
                if self.board.is_empty(row, col) is not False:
                    return False
        return size > 0
