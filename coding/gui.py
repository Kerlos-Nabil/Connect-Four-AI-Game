"""Tkinter GUI controller for Connect Four (vs AI and 2-Player modes)."""

import math
import queue
import threading
import tkinter as tk
from tkinter import messagebox

from ai_engine import minimax
from board import (
    create_board,
    get_open_row,
    get_valid_cols,
    has_won,
    is_board_full,
    is_valid_col,
)
from config import (
    AI,
    AI_POLL_INTERVAL,
    BOARD_BG,
    CELL_OUTLINE,
    CELL_SIZE,
    COLORS,
    COLS,
    DROP_DELAY,
    EMPTY,
    HOVER_BG,
    MAX_DEPTH,
    MODE_AI,
    MODE_PVP,
    PADDING,
    PLAYER_1,
    PLAYER_2,
    ROWS,
)


class ConnectFourGUI:
    """Manages rendering, input locking, animations, game modes, and AI turns."""

    def __init__(self, root):
        self.root = root
        self.root.title("Connect Four")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.board = create_board()
        self.game_mode = MODE_AI
        self.current_player = PLAYER_1
        self.is_busy = False
        self.game_id = 0
        self._after_id = None
        self._closed = False
        self.ai_queue = queue.Queue()

        self._build_widgets()
        self._update_turn_status()
        self.sync_board()

    def _build_widgets(self):
        """Create the status header, mode selector, New Game button, and board grid."""
        header = tk.Frame(self.root, padx=10, pady=8)
        header.pack(fill=tk.X)

        self.status_var = tk.StringVar()
        tk.Label(header, textvariable=self.status_var, font=("Segoe UI", 11, "bold")).pack(
            side=tk.LEFT
        )

        controls = tk.Frame(header)
        controls.pack(side=tk.RIGHT)

        self.mode_var = tk.StringVar(value=self.game_mode)
        tk.Radiobutton(
            controls,
            text="vs AI",
            variable=self.mode_var,
            value=MODE_AI,
            indicatoron=False,
            padx=8,
            pady=2,
            command=self.on_mode_change,
        ).pack(side=tk.LEFT, padx=(0, 4))
        tk.Radiobutton(
            controls,
            text="2 Players",
            variable=self.mode_var,
            value=MODE_PVP,
            indicatoron=False,
            padx=8,
            pady=2,
            command=self.on_mode_change,
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(controls, text="New Game", command=self.reset_game, padx=10).pack(
            side=tk.LEFT
        )

        self.canvas = tk.Canvas(
            self.root,
            width=COLS * CELL_SIZE,
            height=ROWS * CELL_SIZE,
            bg=BOARD_BG,
            highlightthickness=0,
        )
        self.canvas.pack()

        # Single reusable highlight rectangle placed behind all board cells
        self.hover_rect = self.canvas.create_rectangle(
            0, 0, CELL_SIZE, ROWS * CELL_SIZE, fill=HOVER_BG, outline="", state="hidden"
        )

        # Pre-allocate all oval items once to avoid flickering and item churn
        self.cell_items = []
        for r in range(ROWS):
            row_items = []
            for c in range(COLS):
                x1 = c * CELL_SIZE + PADDING
                y1 = r * CELL_SIZE + PADDING
                x2 = (c + 1) * CELL_SIZE - PADDING
                y2 = (r + 1) * CELL_SIZE - PADDING
                item = self.canvas.create_oval(
                    x1, y1, x2, y2, fill=COLORS[EMPTY], outline=CELL_OUTLINE, width=2
                )
                row_items.append(item)
            self.cell_items.append(row_items)

        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_hover)
        self.canvas.bind("<Leave>", lambda _event: self._clear_hover())

    def _schedule(self, delay_ms, callback, *args):
        """Schedule a single tracked callback unless the window is closing."""
        if self._closed:
            return
        self._cancel_pending()
        self._after_id = self.root.after(delay_ms, callback, *args)

    def _cancel_pending(self):
        """Cancel any pending scheduled UI callback."""
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def sync_board(self):
        """Update every canvas cell color to match the logical board state."""
        for r in range(ROWS):
            for c in range(COLS):
                self.canvas.itemconfig(self.cell_items[r][c], fill=COLORS[self.board[r][c]])

    def _is_human_turn(self):
        """Return True when the active turn accepts local mouse input."""
        if self.is_busy:
            return False
        if self.current_player == PLAYER_1:
            return True
        return self.game_mode == MODE_PVP and self.current_player == PLAYER_2

    def _update_turn_status(self):
        """Update the status bar text to reflect the active mode and player."""
        if self.game_mode == MODE_PVP:
            label = (
                "Player 1's turn (Red)"
                if self.current_player == PLAYER_1
                else "Player 2's turn (Yellow)"
            )
        elif self.current_player == PLAYER_1:
            label = "Your turn (Red)"
        else:
            label = "AI is thinking..."
        self.status_var.set(label)

    def on_mode_change(self):
        """Switch between vs AI and 2-player local mode and restart the board."""
        selected = self.mode_var.get()
        if selected != self.game_mode:
            self.game_mode = selected
            self.reset_game()

    def _clear_hover(self):
        """Hide the column hover highlight."""
        self.canvas.itemconfig(self.hover_rect, state="hidden")

    def on_hover(self, event):
        """Highlight the hovered column when it is valid for human input."""
        if self._closed or not self._is_human_turn():
            self._clear_hover()
            return

        col = event.x // CELL_SIZE
        if 0 <= col < COLS and is_valid_col(self.board, col):
            x1 = col * CELL_SIZE
            self.canvas.coords(self.hover_rect, x1, 0, x1 + CELL_SIZE, ROWS * CELL_SIZE)
            self.canvas.itemconfig(self.hover_rect, state="normal")
        else:
            self._clear_hover()

    def animate_drop(self, col, target_row, player, on_complete, row=0):
        """Visually drop a piece down col without mutating board until it lands."""
        if self._closed:
            return

        if row > 0:
            self.canvas.itemconfig(self.cell_items[row - 1][col], fill=COLORS[EMPTY])

        self.canvas.itemconfig(self.cell_items[row][col], fill=COLORS[player])

        if row < target_row:
            self._schedule(DROP_DELAY, self.animate_drop, col, target_row, player, on_complete, row + 1)
        else:
            self.board[target_row][col] = player
            # Flush the final canvas frame and yield to the event loop before showing alerts
            self.canvas.update_idletasks()
            self._schedule(DROP_DELAY, on_complete, player)

    def on_click(self, event):
        """Handle human player column selection when input is unlocked."""
        if self._closed or not self._is_human_turn():
            return

        col = event.x // CELL_SIZE
        if not (0 <= col < COLS) or not is_valid_col(self.board, col):
            return

        active_player = self.current_player
        target_row = get_open_row(self.board, col)
        self.is_busy = True
        self.current_player = None
        self._clear_hover()
        self.animate_drop(col, target_row, active_player, self.finish_turn)

    def start_ai_turn(self):
        """Compute the AI's next move on a worker thread so the GUI stays responsive."""
        if self._closed:
            return

        self.current_player = AI
        self.is_busy = True
        self.status_var.set("AI is thinking...")

        # Snapshot board and game_id so resets discard stale background results
        game_id = self.game_id
        board_snapshot = [row[:] for row in self.board]

        def compute_move():
            _, col = minimax(board_snapshot, MAX_DEPTH, -math.inf, math.inf, True)
            self.ai_queue.put((game_id, col))

        threading.Thread(target=compute_move, daemon=True).start()
        self._schedule(AI_POLL_INTERVAL, self._poll_ai_result, game_id)

    def _poll_ai_result(self, game_id):
        """Check the AI result queue and animate the chosen move once ready."""
        if self._closed or game_id != self.game_id:
            return

        try:
            result_game_id, col = self.ai_queue.get_nowait()
        except queue.Empty:
            self._schedule(AI_POLL_INTERVAL, self._poll_ai_result, game_id)
            return

        if result_game_id != self.game_id:
            return

        if col is None or not is_valid_col(self.board, col):
            valid_cols = get_valid_cols(self.board)
            if not valid_cols:
                self.finish_turn(AI)
                return
            col = valid_cols[0]

        target_row = get_open_row(self.board, col)
        self.animate_drop(col, target_row, AI, self.finish_turn)

    def finish_turn(self, player):
        """Check for win/draw states after a landed piece and advance the turn."""
        if self._closed:
            return

        if has_won(self.board, player):
            if self.game_mode == MODE_PVP:
                winner_text = "Player 1 wins!" if player == PLAYER_1 else "Player 2 wins!"
            else:
                winner_text = "You win!" if player == PLAYER_1 else "AI wins!"
            self.status_var.set(winner_text)
            self.is_busy = True
            self.root.update_idletasks()
            messagebox.showinfo("Winner", winner_text)
            if not self._closed:
                self.reset_game()
            return

        if is_board_full(self.board):
            self.status_var.set("Draw!")
            self.is_busy = True
            self.root.update_idletasks()
            messagebox.showinfo("Draw", "Draw!")
            if not self._closed:
                self.reset_game()
            return

        if self.game_mode == MODE_PVP:
            self.current_player = PLAYER_2 if player == PLAYER_1 else PLAYER_1
            self.is_busy = False
            self._update_turn_status()
        elif player == PLAYER_1:
            self._schedule(150, self.start_ai_turn)
        else:
            self.current_player = PLAYER_1
            self.is_busy = False
            self._update_turn_status()

    def reset_game(self):
        """Cancel active callbacks, clear the board, and start a fresh game."""
        self._cancel_pending()
        self.game_id += 1

        while not self.ai_queue.empty():
            try:
                self.ai_queue.get_nowait()
            except queue.Empty:
                break

        self.board = create_board()
        self.current_player = PLAYER_1
        self.is_busy = False
        self._update_turn_status()
        self._clear_hover()
        self.sync_board()

    def on_close(self):
        """Cleanly cancel pending tasks before destroying the Tkinter window."""
        self._closed = True
        self._cancel_pending()
        self.root.destroy()
