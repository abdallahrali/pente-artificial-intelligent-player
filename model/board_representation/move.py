"""Move representation on the Pente board."""


class Move:
    """Represents a stone placement at a board coordinate."""

    def __init__(self, row: int, col: int) -> None:
        """Initialize a move at the given board row and column."""
        self._row: int = row
        self._col: int = col

    def get_row(self) -> int:
        """Return the row index of the move."""
        return self._row

    def get_col(self) -> int:
        """Return the column index of the move."""
        return self._col

    def __eq__(self, other: object) -> bool:
        """Return True if other is a Move with the same row and column."""
        if not isinstance(other, Move):
            return NotImplemented
        return self._row == other._row and self._col == other._col

    def __hash__(self) -> int:
        """Return a hash based on row and column coordinates."""
        return hash((self._row, self._col))

    def __repr__(self) -> str:
        """Return a readable string representation of the move."""
        return f"Move(row={self._row}, col={self._col})"
