"""Application entry point for the Pente Intelligent Player."""
import tkinter as tk
from view.game_view import GameView

def main() -> None:
    """Launch the Pente application."""
    root = tk.Tk()
    view = GameView(root)

    # After member 6 finishes please do uncomment these 2 lines :D <3
    #controller = GameController(view)
    #view.set_controller(controller)

    root.mainloop()
    pass


if __name__ == "__main__":
    main()
