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
        game_status: Optional[GameStatus] = None,
    ) -> None:

    
        """Initialize the game with board, players, and status."""

        self.board: Board = board if board != None else Board()
        self.players: list[Player] = players if players != None else []
        self.current_player: Optional[Player] = current_player
        self.game_status: GameStatus = (game_status if game_status != None else GameStatus.NOT_STARTED)
        self.move_history: list[dict] = []


    def start_game(self) -> None:
        """Initialize or reset the board, captures, and turn state to begin a match."""

        board_size = getattr(self.board, "_size", 19)
        self.board = Board(size=board_size)
        for player in self.players:
            player.reset_captured_pairs()

        white_player = next(
            (p for p in self.players if p.get_color() == Stone.WHITE),
            None,
        )
        if white_player is not None:
            self.current_player = white_player
        else:
            self.current_player = self.players[0] if self.players else None

        self.move_history = []
        self.game_status = GameStatus.IN_PROGRESS

    def make_move(self, move: Move) -> bool:
        """Validate and apply a move, update status, and return whether it succeeded."""

        if (self.game_status != GameStatus.IN_PROGRESS or self.current_player is None or move is None):
            return False

        if not PenteRules.is_valid_move(self.board, move):
            return False

        player_color = self.current_player.get_color()
        self.board.place_stone(move, player_color)

        captured_moves = PenteRules.apply_captures(self.board, move, player_color)
        captured_pairs = len(captured_moves) // 2
        if captured_pairs > 0:
            self.current_player.add_captured_pairs(captured_pairs)

        self._record_move_history(move, player_color, captured_pairs)

        if PenteRules.check_winner(self.board, self.current_player, move):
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
            move_history=self.move_history,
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
        saved_history = getattr(state, "move_history", None)
        self.move_history = copy.deepcopy(saved_history) if saved_history is not None else []

        self.current_player = next(
            (
                player
                for player in self.players
                if player.get_color() == state.current_player_color
            ),
            self.players[0] if self.players else None,
        )

    def undo_last_move(self) -> bool:
        """Revert the most recent move using move_history and restore board, captures, and turn."""
        if not self.move_history:
            return False

        popped = self.move_history.pop()
        if self.move_history:
            prev = self.move_history[-1]
            prev_board = prev["board"]
            self.board = (
                prev_board.copy() if hasattr(prev_board, "copy") else copy.deepcopy(prev_board)
            )
            black_caps = prev.get("black_captures", 0)
            white_caps = prev.get("white_captures", 0)
        else:
            board_size = getattr(self.board, "_size", 19)
            self.board = Board(size=board_size)
            black_caps = 0
            white_caps = 0

        for player in self.players:
            player.reset_captured_pairs()
            caps = black_caps if player.get_color() == Stone.BLACK else white_caps
            if caps > 0:
                player.add_captured_pairs(caps)

        undone_color = popped.get("color")
        if undone_color is not None:
            self.current_player = next(
                (p for p in self.players if p.get_color() == undone_color),
                self.players[0] if self.players else None,
            )

        self.game_status = GameStatus.IN_PROGRESS
        return True

    def _record_move_history(
        self, move: Move, player_color: Stone, captured_pairs: int = 0
    ) -> None:
        """Append a board snapshot and metadata for a committed move."""
        black_captures = next(
            (p.get_captured_pairs() for p in self.players if p.get_color() == Stone.BLACK),
            0,
        )
        white_captures = next(
            (p.get_captured_pairs() for p in self.players if p.get_color() == Stone.WHITE),
            0,
        )
        board_snapshot = self.board.copy() if hasattr(self.board, "copy") else copy.deepcopy(self.board)
        self.move_history.append(
            {
                "move": copy.deepcopy(move),
                "color": player_color,
                "board": board_snapshot,
                "black_captures": black_captures,
                "white_captures": white_captures,
                "captured_pairs": captured_pairs,
            }
        )

    def _is_board_full(self) -> bool:
        """Return True when every intersection on the board is occupied."""
        
        size = getattr(self.board, "_size", 19)
        for row in range(size):
            for col in range(size):
                if self.board.is_empty(row, col) is not False:
                    return False
        return size > 0
