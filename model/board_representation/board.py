"""Board representation for Pente."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from model.board_representation.stone import Stone

if TYPE_CHECKING:
    from model.board_representation.move import Move


class Board:
    """Represents the 2D grid of stones on a Pente board."""

    def __init__(
        self,
        size: int = 19,
        grid: Optional[list[list[Stone]]] = None,
    ) -> None:
        """Initialize the board with a dimension size and 2D stone grid."""
        if size <= 0:
            raise ValueError(f"Board size must be positive, got {size}.")

        self._size: int = size
        if grid is not None:
            if len(grid) != size or any(len(row) != size for row in grid):
                raise ValueError(
                    f"Provided grid dimensions do not match board size {size}x{size}."
                )
            self._grid: list[list[Stone]] = [list(row) for row in grid]
        else:
            self._grid = [[Stone.EMPTY for _ in range(size)] for _ in range(size)]

    def in_bounds(self, row: int, col: int) -> bool:
        """Return True if (row, col) is within the board boundaries."""
        return (
            isinstance(row, int)
            and not isinstance(row, bool)
            and isinstance(col, int)
            and not isinstance(col, bool)
            and 0 <= row < self._size
            and 0 <= col < self._size
        )

    def _validate_coordinates(self, row: int, col: int) -> None:
        """Raise IndexError if (row, col) is outside the board boundaries."""
        if not self.in_bounds(row, col):
            raise IndexError(
                f"Coordinates ({row}, {col}) out of bounds for {self._size}x{self._size} board."
            )

    def get_stone(self, row: int, col: int) -> Stone:
        """Return the stone at the given board coordinates."""
        self._validate_coordinates(row, col)
        return self._grid[row][col]

    def place_stone(self, move: Move, stone: Stone) -> None:
        """Place a stone on the board at the specified move coordinates."""
        if stone == Stone.EMPTY:
            raise ValueError("Cannot place Stone.EMPTY; use remove_stone instead.")
        row, col = move.get_row(), move.get_col()
        self._validate_coordinates(row, col)
        if self._grid[row][col] != Stone.EMPTY:
            raise ValueError(f"Intersection ({row}, {col}) is already occupied.")
        self._grid[row][col] = stone

    def remove_stone(self, row: int, col: int) -> None:
        """Remove a stone from the board at the given coordinates."""
        self._validate_coordinates(row, col)
        self._grid[row][col] = Stone.EMPTY

    def copy(self) -> Board:
        """Return a deep copy of the current board."""
        return Board(size=self._size, grid=[row[:] for row in self._grid])

    def is_empty(self, row: int, col: int) -> bool:
        """Check whether the intersection at the given coordinates is empty."""
        self._validate_coordinates(row, col)
        return self._grid[row][col] == Stone.EMPTY
