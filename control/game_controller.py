"""Game controller mediating between the Pente model, persistence, and Tkinter view."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from model.board_representation.move import Move
    from model.game_management.game import Game
    from service.persistence.game_persistence import GamePersistence
    from view.game_view import GameView


class GameController:
    """Coordinates user actions, AI turns, display updates, and session persistence."""

    def __init__(
        self,
        game: Optional[Game] = None,
        persistence: Optional[GamePersistence] = None,
        view: Optional[GameView] = None,
    ) -> None:
        """Initialize the controller with game model, persistence service, and Tkinter view."""
        pass

    def start_new_game(self) -> None:
        """Start a new match and refresh the view."""
        pass

    def handle_player_move(self, move: Move) -> None:
        """Process a move from a human player and update the game state."""
        pass

    def request_ai_move(self) -> Optional[Move]:
        """Request and return a move from the current AI player."""
        pass

    def update_game_display(self) -> None:
        """Synchronize the Tkinter view with the current game state."""
        pass

    def save_session(self) -> None:
        """Capture a GameState snapshot and persist it via GamePersistence."""
        pass

    def load_session(self) -> None:
        """Load a GameState snapshot via GamePersistence and restore the match."""
        pass
