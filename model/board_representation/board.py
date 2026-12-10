"""Board representation for Pente."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from model.board_representation.move import Move
    from model.board_representation.stone import Stone


class Board:
    """Represents the 2D grid of stones on a Pente board."""

    def __init__(
        self,
        size: int = 19,
        grid: Optional[list[list[Stone]]] = None,
    ) -> None:
        """Initialize the board with a dimension size and 2D stone grid."""
        self._size: int = size
        self._grid: list[list[Stone]] = grid if grid is not None else []

    def get_stone(self, row: int, col: int) -> Stone:
        """Return the stone at the given board coordinates."""
        pass

    def place_stone(self, move: Move, stone: Stone) -> None:
        """Place a stone on the board at the specified move coordinates."""
        pass

    def remove_stone(self, row: int, col: int) -> None:
        """Remove a stone from the board at the given coordinates."""
        pass

    def copy(self) -> Board:
        """Return a deep copy of the current board."""
        pass

    def is_empty(self, row: int, col: int) -> bool:
        """Check whether the intersection at the given coordinates is empty."""
        pass
