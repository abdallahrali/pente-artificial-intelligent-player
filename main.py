"""Application entry point for the Pente Intelligent Player."""
import tkinter as tk
from view.game_view import GameView
from control.game_controller import GameController

def main() -> None:
    """Launch the Pente application."""
    root = tk.Tk()
    view = GameView(root)

    controller = GameController(view)
    view.set_controller(controller)

    root.mainloop()


if __name__ == "__main__":
    main()
