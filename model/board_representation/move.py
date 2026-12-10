"""Move representation on the Pente board."""


class Move:
    """Represents a stone placement at a board coordinate."""

    def __init__(self, row: int, col: int) -> None:
        """Initialize a move at the given board row and column."""
        self._row: int = row
        self._col: int = col

    def get_row(self) -> int:
        """Return the row index of the move."""
        pass

    def get_col(self) -> int:
        """Return the column index of the move."""
        pass
