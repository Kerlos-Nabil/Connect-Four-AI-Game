"""Application entry point for the Connect Four game."""

import tkinter as tk

from gui import ConnectFourGUI


def main():
    """Launch the Connect Four Tkinter application."""
    root = tk.Tk()
    ConnectFourGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
