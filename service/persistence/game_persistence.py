"""Session save and load service."""

from __future__ import annotations

import pickle
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from model.persistence.game_state import GameState


class GamePersistence:
    """Handles persisting and restoring serialized game state on disk using pickle."""

    def __init__(self, save_file_path: str = "savegame.pkl") -> None:
        """Initialize the persistence service with a target save file path."""
        pass

    def save_game(self, state: GameState) -> None:
        """Serialize and write a GameState object to disk using pickle."""
        pass

    def load_game(self) -> GameState:
        """Read and deserialize a GameState object from disk using pickle."""
        pass
