"""Session save and load service."""

from __future__ import annotations

import os
import pickle
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from model.persistence.game_state import GameState


class GamePersistence:
    """Handles persisting and restoring serialized game state on disk using pickle."""

    def __init__(self, save_file_path: str = "savegame.pkl") -> None:
        """Initialize the persistence service with a target save file path."""
        self.save_file_path: str=save_file_path

    def save_game(self, state: GameState) -> None:
        """Serialize and write a GameState object to disk using pickle."""
        if state is None:
            raise ValueError("Can't save an empty game state")

        #Check if directory path is valid
        direc=os.path.dirname(os.path.abspath(self.save_file_path))
        if direc:
            os.makedirs(direc,exist_ok=True)
        with open(self.save_file_path,"wb") as file:
            pickle.dump(state,file,protocol=pickle.HIGHEST_PROTOCOL)

    def load_game(self) -> GameState:
        """Read and deserialize a GameState object from disk using pickle."""
        #Check if saved file exists
        if not os.path.exists(self.save_file_path):
            raise FileNotFoundError(f"Save file not found: {self.save_file_path}")
        with open(self.save_file_path,"rb") as file:
            loaded=pickle.load(file)

        from model.persistence.game_state import GameState as GameStateCls

        if not isinstance(loaded,GameStateCls):
            raise TypeError(
                f"Invalid save file '{self.save_file_path}': expected GameState, "
                f"got {type(loaded).__name__}"
            )
        return loaded