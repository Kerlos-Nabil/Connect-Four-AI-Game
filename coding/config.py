"""Configuration constants for the Connect Four game, AI, and Tkinter UI."""

# Board dimensions and cell layout
ROWS = 6
COLS = 7
CELL_SIZE = 80
PADDING = 8

# Piece identifiers
EMPTY = 0
PLAYER = 1
AI = 2
PLAYER_1 = PLAYER
PLAYER_2 = AI

# Supported game modes
MODE_AI = "vs_ai"
MODE_PVP = "vs_player"

# Color palette
COLORS = {
    EMPTY: "#f8fafc",
    PLAYER: "#ef4444",
    AI: "#facc15",
}

BOARD_BG = "#1d4ed8"
HOVER_BG = "#2563eb"
CELL_OUTLINE = "#1e3a8a"

# AI search and animation timings
MAX_DEPTH = 4  # Lookahead depth for Minimax search
DROP_DELAY = 65  # Delay in milliseconds between drop animation frames
AI_POLL_INTERVAL = 20  # Queue polling interval in milliseconds
