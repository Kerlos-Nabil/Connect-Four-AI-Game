"""Heuristic evaluation and Minimax search with alpha-beta pruning."""

import math

from board import get_open_row, get_valid_cols, has_won, is_terminal, iter_windows
from config import AI, COLS, EMPTY, PLAYER, ROWS


def score_window(window, piece):
    """Evaluate a 4-cell window based on piece counts and immediate threats."""
    score = 0
    opponent = PLAYER if piece == AI else AI

    if window.count(piece) == 4:
        score += 100
    elif window.count(piece) == 3 and window.count(EMPTY) == 1:
        score += 10
    elif window.count(piece) == 2 and window.count(EMPTY) == 2:
        score += 5

    # Heavily penalize unblocked three-in-a-row threats by the opponent
    if window.count(opponent) == 3 and window.count(EMPTY) == 1:
        score -= 80

    return score


def score_position(board):
    """Compute a heuristic score for non-terminal board states favoring the AI."""
    center_col = [board[r][COLS // 2] for r in range(ROWS)]
    score = center_col.count(AI) * 6  # Reward center column control
    return score + sum(score_window(window, AI) for window in iter_windows(board))


def evaluate(board):
    """Return the exact terminal utility or heuristic board score for the AI."""
    if has_won(board, AI):
        return 100000
    if has_won(board, PLAYER):
        return -100000
    return score_position(board)


def minimax(board, depth, alpha, beta, maximizing):
    """Return (best_score, best_col) using Minimax with alpha-beta pruning."""
    if depth == 0 or is_terminal(board):
        return evaluate(board), None

    valid_cols = get_valid_cols(board)
    piece = AI if maximizing else PLAYER
    best_score = -math.inf if maximizing else math.inf
    best_col = valid_cols[0]

    for col in valid_cols:
        row = get_open_row(board, col)
        board[row][col] = piece
        score, _ = minimax(board, depth - 1, alpha, beta, not maximizing)
        board[row][col] = EMPTY  # Restore board state before checking the next move

        if (maximizing and score > best_score) or (not maximizing and score < best_score):
            best_score, best_col = score, col

        if maximizing:
            alpha = max(alpha, score)
        else:
            beta = min(beta, score)

        if alpha >= beta:
            break

    return best_score, best_col
