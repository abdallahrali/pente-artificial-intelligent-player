"""Game controller mediating between the Pente model, persistence, and Tkinter view."""

from __future__ import annotations

import copy
import os
import threading
from typing import TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from model.players.player import Player
    from view.game_view import GameView

from model.board_representation.move import Move
from model.board_representation.stone import Stone
from model.game_management.game_status import GameStatus
from model.game_management.game import Game
from model.players.ai_player import AIPlayer
from model.players.human_player import HumanPlayer
from service.ai_engine.heuristic_evaluator import HeuristicEvaluator
from service.ai_engine.minimax_ai import MinimaxAI
from service.ai_engine.pattern_heuristic_evaluator import PatternHeuristicEvaluator
from service.game_rules.pente_rules import PenteRules
from service.persistence.game_persistence import GamePersistence


class GameController:
    """Coordinates user actions, AI turns, display updates, and session persistence."""

    _DIFFICULTY_PRESETS: dict[str, tuple[int, float]] = {
        "Easy": (1, 1.0),
        "Medium": (2, 2.0),
        "Hard": (3, 5.0),
    }

    _DIFFICULTY_DEPTHS: dict[str, int] = {
        name: preset[0] for name, preset in _DIFFICULTY_PRESETS.items()
    }

    def __init__(
        self,
        game: Optional[Union[Game, GameView]] = None,
        persistence: Optional[GamePersistence] = None,
        view: Optional[GameView] = None,
    ) -> None:
        """Initialize the controller with game model, persistence service, and view."""
        if (
            game is not None
            and view is None
            and hasattr(game, "update_board")
            and not hasattr(game, "make_move")
        ):
            view = game  
            game = None

        self.game: Game = game if isinstance(game, Game) else Game()
        self.persistence: GamePersistence = (
            persistence if persistence is not None else GamePersistence()
        )
        self.view: Optional[GameView] = view
        self._ai_thinking: bool = False
        self._session_version: int = 0
        self._last_move: Optional[Move] = None
        self._history_view_index: Optional[int] = None
        self._paused: bool = False
        self._ai_stop_event: Optional[threading.Event] = None

    def start_new_game(
        self,
        mode: str = "PvAI",
        difficulty: str = "Medium",
        human_color: Stone = Stone.WHITE,
        heuristic: Optional[HeuristicEvaluator] = None,
        white_heuristic: Optional[HeuristicEvaluator] = None,
        black_heuristic: Optional[HeuristicEvaluator] = None,
        depth: Optional[int] = None,
        time_limit: Optional[float] = None,
    ) -> None:
        """Configure players for the chosen mode/difficulty/heuristic, start a match, and refresh the view."""
        self._session_version += 1
        self._cancel_ai_search()
        self._ai_thinking = False
        self._last_move = None
        self._history_view_index = None
        self._paused = False

        preset_depth, preset_time = self._DIFFICULTY_PRESETS.get(difficulty, (2, 2.0))
        resolved_depth = max(1, int(depth)) if depth is not None else preset_depth
        resolved_time = max(0.1, float(time_limit)) if time_limit is not None else preset_time

        if mode == "PvP":
            self.game.players = [
                HumanPlayer("White", Stone.WHITE),
                HumanPlayer("Black", Stone.BLACK),
            ]
        elif mode == "AIvAI":
            white_ai = self._create_minimax_ai(
                resolved_depth, time_limit=resolved_time, evaluator=white_heuristic or heuristic
            )
            black_ai = self._create_minimax_ai(
                resolved_depth, time_limit=resolved_time, evaluator=black_heuristic or heuristic
            )
            self.game.players = [
                AIPlayer("White (AI)", Stone.WHITE, ai=white_ai),
                AIPlayer("Black (AI)", Stone.BLACK, ai=black_ai),
            ]
        else:
            ai_engine = self._create_minimax_ai(
                resolved_depth, time_limit=resolved_time, evaluator=heuristic
            )
            if human_color == Stone.WHITE:
                self.game.players = [
                    HumanPlayer("White", Stone.WHITE),
                    AIPlayer("Black (AI)", Stone.BLACK, ai=ai_engine),
                ]
            else:
                self.game.players = [
                    AIPlayer("White (AI)", Stone.WHITE, ai=ai_engine),
                    HumanPlayer("Black", Stone.BLACK),
                ]

        self.game.start_game()
        self.update_game_display()

        if self._is_ai_turn():
            self._schedule_ai_turn()

    def handle_player_move(
        self,
        move_or_row: Union[Move, int],
        col: Optional[int] = None,
    ) -> None:
        """Process a human player's move (from row/col click or Move object) and update state."""
        if self._ai_thinking or self._paused or self.is_viewing_history():
            return

        status = self.game.get_game_status()
        if status == GameStatus.NOT_STARTED:
            if self.view is not None:
                self.view.show_message("Start Game", "Click 'New Game' to begin a match.")
            return

        if status != GameStatus.IN_PROGRESS or self._is_ai_turn():
            return

        move = Move(int(move_or_row), int(col)) if col is not None else move_or_row  

        if not self.game.make_move(move):
            return

        self._last_move = move
        self.update_game_display()
        if self.view is not None and hasattr(self.view, "root") and hasattr(self.view.root, "update_idletasks"):
            self.view.root.update_idletasks()
        self._announce_if_game_over()

        if self.game.get_game_status() == GameStatus.IN_PROGRESS and self._is_ai_turn():
            self._schedule_ai_turn()

    def can_play_at(self, row: int, col: int) -> bool:
        """Return True if a human player can currently play at (row, col)."""
        if self._ai_thinking or self._paused or self.is_viewing_history():
            return False
        if self.game.get_game_status() != GameStatus.IN_PROGRESS:
            return False
        if self._is_ai_turn():
            return False
        return PenteRules.is_valid_move(self.game.board, Move(row, col))

    def is_paused(self) -> bool:
        """Return True when the game and AI engine are paused."""
        return self._paused

    def toggle_pause(self) -> None:
        """Pause or resume the active match and AI search."""
        if self.game.get_game_status() != GameStatus.IN_PROGRESS:
            return

        if not self._paused:
            self._paused = True
            if self._ai_thinking:
                self._session_version += 1
                self._cancel_ai_search()
                self._ai_thinking = False
            self.update_game_display()
        else:
            self._paused = False
            self.update_game_display()
            if self.game.get_game_status() == GameStatus.IN_PROGRESS and self._is_ai_turn():
                self._schedule_ai_turn()

    def undo_move(self) -> None:
        """Undo the last move (or AI+human pair in PvAI) and restore the previous board state."""
        history = getattr(self.game, "move_history", [])
        if not history:
            return

        if self._ai_thinking:
            self._session_version += 1
            self._cancel_ai_search()
            self._ai_thinking = False

        self._history_view_index = None

        
        
        human_player = next((p for p in self.game.players if isinstance(p, HumanPlayer)), None)
        ai_player = next((p for p in self.game.players if isinstance(p, AIPlayer)), None)
        if (
            human_player is not None
            and ai_player is not None
            and len(history) >= 2
            and history[-1].get("color") == ai_player.get_color()
            and (
                isinstance(self.game.current_player, HumanPlayer)
                or self.game.get_game_status() != GameStatus.IN_PROGRESS
            )
        ):
            self.game.undo_last_move()
            self.game.undo_last_move()
        else:
            self.game.undo_last_move()

        updated_history = getattr(self.game, "move_history", [])
        self._last_move = updated_history[-1]["move"] if updated_history else None
        self.update_game_display()

        if (
            not self._paused
            and self.game.get_game_status() == GameStatus.IN_PROGRESS
            and self._is_ai_turn()
        ):
            self._schedule_ai_turn()

    def is_viewing_history(self) -> bool:
        """Return True when the user is previewing a historical move instead of the live board."""
        return self._history_view_index is not None

    def view_history_move(self, index: int) -> None:
        """Load the board snapshot for the specified move index in read-only history mode."""
        history = getattr(self.game, "move_history", [])
        if not history or not (0 <= index < len(history)):
            return
        self._history_view_index = index
        self.update_game_display()

    def view_previous_move(self) -> None:
        """Navigate one move backward in the move history."""
        history = getattr(self.game, "move_history", [])
        if not history:
            return
        if self._history_view_index is None:
            self._history_view_index = len(history) - 2 if len(history) >= 2 else 0
        elif self._history_view_index > 0:
            self._history_view_index -= 1
        self.update_game_display()

    def view_next_move(self) -> None:
        """Navigate one move forward in the move history, or return to the live game at the end."""
        history = getattr(self.game, "move_history", [])
        if not history or self._history_view_index is None:
            return
        if self._history_view_index < len(history) - 1:
            self._history_view_index += 1
            self.update_game_display()
        else:
            self.back_to_live_game()

    def back_to_live_game(self) -> None:
        """Exit history preview mode and return to the live game board."""
        if self._history_view_index is None:
            return
        self._history_view_index = None
        self.update_game_display()

    def update_game_display(self) -> None:
        """Synchronize the Tkinter view's board, turn label, capture counts, and move history."""
        if self.view is None:
            return

        history = getattr(self.game, "move_history", [])
        viewing_history = (
            self._history_view_index is not None
            and 0 <= self._history_view_index < len(history)
        )

        if viewing_history:
            entry = history[self._history_view_index]  
            grid = self._extract_board_grid(entry["board"])
            last_move = entry["move"]
            black_captures = entry["black_captures"]
            white_captures = entry["white_captures"]
            color_label = "Black" if entry["color"] == Stone.BLACK else "White"
            turn_text = (
                f"History (Move {self._history_view_index + 1}/{len(history)} - {color_label})"  
            )
        else:
            grid = self._extract_board_grid()
            last_move = self._last_move
            black_captures = self._get_captures_for_color(Stone.BLACK)
            white_captures = self._get_captures_for_color(Stone.WHITE)
            turn_text = self._format_turn_status()

        try:
            self.view.update_board(grid, last_move=last_move)
        except TypeError:
            self.view.update_board(grid)

        self.view.update_status(turn_text, black_captures, white_captures)
        if hasattr(self.view, "update_move_history"):
            self.view.update_move_history(
                history,
                active_index=self._history_view_index if viewing_history else None,
                is_viewing_history=viewing_history,
            )
        if hasattr(self.view, "update_controls_state"):
            can_pause = self.game.get_game_status() == GameStatus.IN_PROGRESS
            self.view.update_controls_state(
                can_undo=len(history) > 0,
                is_paused=self._paused,
                can_pause=can_pause,
            )

    def save_session(self) -> None:
        """Capture a GameState snapshot from Game and save it to disk via GamePersistence."""
        try:
            if self.game.get_game_status() == GameStatus.NOT_STARTED:
                if self.view is not None:
                    self.view.show_message("Save Game", "Start a game before saving.")
                return

            snapshot = self.game.create_snapshot()
            self.persistence.save_game(snapshot)
            if self.view is not None:
                self.view.show_message("Save Game", "Game saved successfully.")
        except Exception as exc:
            if self.view is not None:
                self.view.show_message("Save Error", f"Failed to save game: {exc}")
            else:
                raise

    def load_session(self, show_feedback: bool = True) -> None:
        """Load a GameState snapshot from disk via GamePersistence and restore the match."""
        try:
            snapshot = self.persistence.load_game()
            self._session_version += 1
            self._cancel_ai_search()
            self._ai_thinking = False
            self._history_view_index = None
            self._paused = False
            self.game.restore(snapshot)
            self._reconstruct_opening_history_if_needed()
            history = getattr(self.game, "move_history", [])
            self._last_move = history[-1]["move"] if history else None
            self._sync_view_controls()
            self.update_game_display()
            if show_feedback and self.view is not None:
                self.view.show_message("Load Game", "Game loaded successfully.")

            if self.game.get_game_status() == GameStatus.IN_PROGRESS and self._is_ai_turn():
                self._schedule_ai_turn()
        except Exception as exc:
            if show_feedback and self.view is not None:
                self.view.show_message("Load Error", f"Failed to load game: {exc}")
            else:
                raise

    def _reconstruct_opening_history_if_needed(self) -> None:
        """Register the opening stone in move_history when loading a legacy save with 1 stone."""
        history = getattr(self.game, "move_history", None)
        if history is None or len(history) > 0:
            return
        board = self.game.board
        size = getattr(board, "_size", 19)
        stones = [
            (r, c, board.get_stone(r, c))
            for r in range(size)
            for c in range(size)
            if not board.is_empty(r, c)
        ]
        if len(stones) == 1:
            r, c, color = stones[0]
            board_copy = board.copy() if hasattr(board, "copy") else board
            self.game.move_history.append(
                {
                    "move": Move(r, c),
                    "color": color,
                    "board": board_copy,
                    "black_captures": self._get_captures_for_color(Stone.BLACK),
                    "white_captures": self._get_captures_for_color(Stone.WHITE),
                    "captured_pairs": 0,
                }
            )

    def initialize_session(self) -> None:
        """Load the last saved game on startup if present, otherwise start a new game."""
        save_path = getattr(self.persistence, "save_file_path", "")
        if save_path and os.path.exists(save_path):
            try:
                self.load_session(show_feedback=False)
                return
            except Exception:
                pass

        mode = self.view.mode_var.get() if self.view is not None and hasattr(self.view, "mode_var") else "PvAI"
        difficulty = self.view.diff_var.get() if self.view is not None and hasattr(self.view, "diff_var") else "Medium"
        human_color = (
            self.view.get_selected_color()
            if self.view is not None and hasattr(self.view, "get_selected_color")
            else Stone.WHITE
        )
        heuristic = (
            self.view.get_selected_heuristic()
            if self.view is not None and hasattr(self.view, "get_selected_heuristic")
            else PatternHeuristicEvaluator()
        )
        white_heuristic = (
            self.view.get_selected_white_heuristic()
            if self.view is not None and hasattr(self.view, "get_selected_white_heuristic")
            else None
        )
        black_heuristic = (
            self.view.get_selected_black_heuristic()
            if self.view is not None and hasattr(self.view, "get_selected_black_heuristic")
            else None
        )
        depth = (
            self.view.get_selected_depth()
            if self.view is not None and hasattr(self.view, "get_selected_depth")
            else None
        )
        time_limit = (
            self.view.get_selected_time_limit()
            if self.view is not None and hasattr(self.view, "get_selected_time_limit")
            else None
        )
        self.start_new_game(
            mode=mode,
            difficulty=difficulty,
            human_color=human_color,
            heuristic=heuristic,
            white_heuristic=white_heuristic,
            black_heuristic=black_heuristic,
            depth=depth,
            time_limit=time_limit,
        )

    def has_active_moves(self) -> bool:
        """Return True if a match is in progress and at least one stone is on the board."""
        if self.game.get_game_status() != GameStatus.IN_PROGRESS:
            return False
        board = self.game.board
        size = getattr(board, "_size", 19)
        for r in range(size):
            for c in range(size):
                if not board.is_empty(r, c):
                    return True
        return False

    def _sync_view_controls(self) -> None:
        """Sync the view's mode, difficulty, color, and heuristic widgets with the current game players."""
        if self.view is None or not hasattr(self.view, "sync_controls"):
            return

        ai_players = [p for p in self.game.players if isinstance(p, AIPlayer)]
        human_player = next((p for p in self.game.players if isinstance(p, HumanPlayer)), None)

        if len(ai_players) == 2 and human_player is None:
            white_ai = next((p for p in ai_players if p.get_color() == Stone.WHITE), ai_players[0])
            black_ai = next((p for p in ai_players if p.get_color() == Stone.BLACK), ai_players[1])
            ai_engine = getattr(white_ai, "_ai", None)
            depth = getattr(ai_engine, "search_depth", 2)
            time_limit = float(getattr(ai_engine, "time_limit", 2.0))
            difficulty = self._match_difficulty_preset(depth, time_limit)
            white_heur = getattr(ai_engine, "evaluator", None)
            black_heur = getattr(getattr(black_ai, "_ai", None), "evaluator", None)
            self.view.sync_controls(
                mode="AIvAI",
                difficulty=difficulty,
                white_heuristic=white_heur,
                black_heuristic=black_heur,
                depth=depth,
                time_limit=time_limit,
            )
        elif ai_players:
            ai_player = ai_players[0]
            mode = "PvAI"
            human_color = (
                "Black"
                if human_player is not None and human_player.get_color() == Stone.BLACK
                else "White"
            )
            ai_engine = getattr(ai_player, "_ai", None)
            depth = getattr(ai_engine, "search_depth", 2)
            time_limit = float(getattr(ai_engine, "time_limit", 2.0))
            difficulty = self._match_difficulty_preset(depth, time_limit)
            heuristic = getattr(ai_engine, "evaluator", None)
            self.view.sync_controls(
                mode=mode,
                difficulty=difficulty,
                human_color=human_color,
                heuristic=heuristic,
                depth=depth,
                time_limit=time_limit,
            )
        elif self.game.players:
            self.view.sync_controls(mode="PvP")

    @classmethod
    def _match_difficulty_preset(cls, depth: int, time_limit: float) -> str:
        """Return matching preset name for (depth, time_limit), or 'Custom'."""
        for name, (preset_depth, preset_time) in cls._DIFFICULTY_PRESETS.items():
            if depth == preset_depth and abs(float(time_limit) - preset_time) < 1e-6:
                return name
        return "Custom"

    def _create_minimax_ai(
        self,
        depth: int,
        time_limit: float = 2.0,
        evaluator: Optional[HeuristicEvaluator] = None,
    ) -> MinimaxAI:
        """Instantiate MinimaxAI with the requested search depth, time limit, and heuristic evaluator."""
        return MinimaxAI(
            search_depth=depth,
            time_limit=time_limit,
            evaluator=evaluator if evaluator is not None else PatternHeuristicEvaluator(),
        )

    def _is_ai_turn(self) -> bool:
        """Return True if the active player is an AIPlayer instance."""
        return isinstance(self.game.current_player, AIPlayer)

    def _get_opponent_player(self) -> Player:
        """Return the opponent Player instance for the active player."""
        current = self.game.current_player
        for player in self.game.players:
            if player is not current:
                return player
        return current  

    def _cancel_ai_search(self) -> None:
        """Signal any active MinimaxAI worker thread to stop early."""
        if self._ai_stop_event is not None:
            self._ai_stop_event.set()
            self._ai_stop_event = None

    def _schedule_ai_turn(self) -> None:
        """Run AI move selection in a background thread so Tkinter remains responsive."""
        if self._paused or not self._is_ai_turn():
            return

        self._cancel_ai_search()
        stop_event = threading.Event()
        self._ai_stop_event = stop_event
        self._ai_thinking = True
        self.update_game_display()

        session_version = self._session_version
        ai_snapshot: AIPlayer = copy.deepcopy(self.game.current_player)  
        if hasattr(ai_snapshot, "_ai") and ai_snapshot._ai is not None:
            ai_snapshot._ai._stop_event = stop_event
        opponent_snapshot: Player = copy.deepcopy(self._get_opponent_player())
        board_snapshot = self.game.board.copy()
        tk_root = getattr(self.view, "root", None)

        if tk_root is not None and hasattr(tk_root, "after"):
            def _worker() -> None:
                try:
                    ai_move = ai_snapshot.make_move(board_snapshot, opponent_snapshot)
                    tk_root.after(0, lambda: self._apply_ai_move(ai_move, session_version))
                except Exception as exc:
                    tk_root.after(0, lambda err=exc: self._handle_ai_error(err, session_version))

            threading.Thread(target=_worker, daemon=True).start()
        else:
            ai_move = ai_snapshot.make_move(board_snapshot, opponent_snapshot)
            self._apply_ai_move(ai_move, session_version)

    def _apply_ai_move(self, ai_move: Optional[Move], session_version: int) -> None:
        """Apply the computed AI move on the main thread if the match session is still active."""
        if session_version != self._session_version:
            return

        self._ai_thinking = False
        if ai_move is not None and self.game.get_game_status() == GameStatus.IN_PROGRESS:
            if self.game.make_move(ai_move):
                self._last_move = ai_move

        self.update_game_display()
        self._announce_if_game_over()

        if self.game.get_game_status() == GameStatus.IN_PROGRESS and self._is_ai_turn():
            self._schedule_ai_turn()

    def _handle_ai_error(self, error: Exception, session_version: int) -> None:
        """Reset thinking state and alert the user if the AI engine raises an exception."""
        if session_version != self._session_version:
            return

        self._ai_thinking = False
        self.update_game_display()
        if self.view is not None:
            self.view.show_message("AI Error", f"AI failed to compute a move: {error}")

    def _extract_board_grid(self, board=None) -> list[list[Stone]]:
        """Convert a Board object into a 2D list for GameView.update_board."""
        board = board if board is not None else self.game.board
        size = getattr(board, "_size", 19)
        if hasattr(board, "get_stone"):
            return [[board.get_stone(r, c) for c in range(size)] for r in range(size)]
        if hasattr(board, "_grid"):
            return board._grid
        return [[Stone.EMPTY] * size for _ in range(size)]

    def _get_captures_for_color(self, color: Stone) -> int:
        """Return the captured pair count for the player assigned to the given stone color."""
        player: Optional[Player] = next(
            (p for p in self.game.players if p.get_color() == color),
            None,
        )
        return player.get_captured_pairs() if player is not None else 0

    def _format_turn_status(self) -> str:
        """Build the status string displayed in GameView's turn label."""
        status = self.game.get_game_status()
        if status == GameStatus.WHITE_WINS:
            return "White Wins!"
        if status == GameStatus.BLACK_WINS:
            return "Black Wins!"
        if status == GameStatus.DRAW:
            return "Draw!"
        if status == GameStatus.NOT_STARTED:
            return "Not Started (Click New Game)"

        current = self.game.current_player
        if current is None:
            return "In Progress"

        color_label = "Black" if current.get_color() == Stone.BLACK else "White"
        if self._paused:
            return f"{color_label} (Paused)"
        if self._ai_thinking:
            return f"{color_label} (AI Thinking...)"
        if isinstance(current, AIPlayer):
            return f"{color_label} (AI)"
        return color_label

    def _announce_if_game_over(self) -> None:
        """Show a popup dialog when the game reaches a win or draw state."""
        if self.view is None:
            return

        status = self.game.get_game_status()
        if status == GameStatus.BLACK_WINS:
            self.view.show_message("Game Over", "Black wins the game!")
        elif status == GameStatus.WHITE_WINS:
            self.view.show_message("Game Over", "White wins the game!")
        elif status == GameStatus.DRAW:
            self.view.show_message("Game Over", "The game ended in a draw!")