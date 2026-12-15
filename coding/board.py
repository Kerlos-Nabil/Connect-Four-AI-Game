"""Board representation, move validation, and win-detection logic."""

from config import AI, COLS, EMPTY, PLAYER, ROWS


def create_board():
    """Return an empty ROWS x COLS Connect Four board."""
    return [[EMPTY] * COLS for _ in range(ROWS)]


def is_valid_col(board, col):
    """Return True if the given column still has space for another piece."""
    return board[0][col] == EMPTY


def get_open_row(board, col):
    """Return the lowest unoccupied row index in col, or None if full."""
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            return r
    return None


def get_valid_cols(board):
    """Return a list of all column indices that can accept a piece."""
    return [c for c in range(COLS) if is_valid_col(board, c)]


def is_board_full(board):
    """Return True if every column on the board is full."""
    return all(board[0][c] != EMPTY for c in range(COLS))


def iter_windows(board):
    """Yield every 4-cell horizontal, vertical, and diagonal window on the board."""
    for r in range(ROWS):
        for c in range(COLS - 3):
            yield [board[r][c + i] for i in range(4)]

    for c in range(COLS):
        for r in range(ROWS - 3):
            yield [board[r + i][c] for i in range(4)]

    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            yield [board[r + i][c + i] for i in range(4)]
            yield [board[r + 3 - i][c + i] for i in range(4)]


def has_won(board, piece):
    """Return True if the specified player has four connected pieces."""
    return any(window.count(piece) == 4 for window in iter_windows(board))


def is_terminal(board):
    """Return True if the game has ended in a win or a draw."""
    return has_won(board, AI) or has_won(board, PLAYER) or is_board_full(board)
