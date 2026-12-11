"""Tkinter board and HUD view for Pente."""
import tkinter as tk
from tkinter import messagebox

class GameView:

    """Tkinter-based graphical interface for rendering the Pente board and controls."""
    def __init__(self, root, controller=None):
        self.root = root
        self.controller = controller  
        self.root.title("Pente AI Game")
        self.root.resizable(False, False)

        # Some constants to use
        self.board_size = 19
        self.cell_size = 32       # Pixels between grid lines
        self.margin = 30          # Padding around the edges
        self.stone_radius = 13    # Size of each stone
        canvas_px = self.margin * 2 + self.cell_size * (self.board_size - 1)

        # --- TOP CONTROL PANEL ---
        top_frame = tk.Frame(self.root, pady=8, padx=10, bg="#f0f0f0")
        top_frame.pack(fill=tk.X)

        # (PvP vs PvAI)
        tk.Label(top_frame, text="Mode:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="PvAI")
        tk.OptionMenu(top_frame, self.mode_var, "PvP", "PvAI").pack(side=tk.LEFT, padx=(2, 10))

        # AI Difficulty
        tk.Label(top_frame, text="Difficulty:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.diff_var = tk.StringVar(value="Medium")
        tk.OptionMenu(top_frame, self.diff_var, "Easy", "Medium", "Hard").pack(side=tk.LEFT, padx=(2, 12))

        # Action Buttons
        tk.Button(top_frame, text="New Game", command=self.on_new_game).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Save", command=self.on_save).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Load", command=self.on_load).pack(side=tk.LEFT, padx=3)

        # --- STATUS & CAPTURED PAIRS BAR ---
        status_frame = tk.Frame(self.root, pady=6, padx=10, bg="#e4e4e4")
        status_frame.pack(fill=tk.X)

        self.turn_label = tk.Label(
            status_frame, text="Turn: Black", font=("Arial", 11, "bold"), bg="#e4e4e4"
        )
        self.turn_label.pack(side=tk.LEFT)

        self.captures_label = tk.Label(
            status_frame, text="Captured Pairs — Black: 0 | White: 0", font=("Arial", 10), bg="#e4e4e4"
        )
        self.captures_label.pack(side=tk.RIGHT)

        # --- ( 19x19 )BOARD CANVAS ---
        self.canvas = tk.Canvas(
            self.root, width=canvas_px, height=canvas_px, bg="#DEB887", highlightthickness=0
        )
        self.canvas.pack(padx=10, pady=10)

      
        self.canvas.bind("<Button-1>", self.on_canvas_click)

  
        self.draw_board()

    def set_controller(self, controller):
        """Allows Member 6 to attach the controller after creating the view."""
        self.controller = controller
        self.on_new_game()

    def draw_board(self):
        """Draws the 19x19 grid lines and traditional Pente star points."""
        self.canvas.delete("all")
        end_pos = self.margin + self.cell_size * (self.board_size - 1)

        # Vertical and horizontal lines.
        for i in range(self.board_size):
            pos = self.margin + i * self.cell_size
            self.canvas.create_line(self.margin, pos, end_pos, pos, fill="#333333")
            self.canvas.create_line(pos, self.margin, pos, end_pos, fill="#333333")

        # Small dots on intersections
        star_points = [(3, 3), (3, 15), (9, 9), (15, 3), (15, 15)]
        for r, c in star_points:
            x = self.margin + c * self.cell_size
            y = self.margin + r * self.cell_size
            self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#333333")

    def update_board(self, grid):

        """
        Redraws the board and places stones based on a 19x19 2D list/grid.

        """
        self.draw_board()
        for row in range(self.board_size):
            for col in range(self.board_size):
                cell = str(grid[row][col]).upper()
                if "BLACK" in cell:
                    self._draw_stone(row, col, "black")
                elif "WHITE" in cell:
                    self._draw_stone(row, col, "white")

    def _draw_stone(self, row, col, color):

        """Helper method to draw a single circular stone at (row, col)."""
        x = self.margin + col * self.cell_size
        y = self.margin + row * self.cell_size
        r = self.stone_radius
        outline = "#111111" if color == "white" else "#000000"
        self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=outline, width=1.5)

    def update_status(self, turn_text, black_captures, white_captures):

        """Called by GameController to update the turn text and capture score."""
        self.turn_label.config(text=f"Turn: {turn_text}")
        self.captures_label.config(
            text=f"Captured Pairs — Black: {black_captures} | White: {white_captures}"
        )

    def show_message(self, title, message):
        """Displays a popup box (useful for win announcements or invalid moves)."""
        messagebox.showinfo(title, message)

    # --- EVENT HANDLERS  ---

    def on_canvas_click(self, event):
        """Converts pixel (x, y) click into grid (row, col) and notifies controller."""
        col = round((event.x - self.margin) / self.cell_size)
        row = round((event.y - self.margin) / self.cell_size)

        # Ignore clicks outside the 19x19 boundaries
        if 0 <= row < self.board_size and 0 <= col < self.board_size:
            if self.controller:
                self.controller.handle_player_move(row, col)
            else:
                # Temporary visual test
                print(f"Clicked intersection: row={row}, col={col}")
                self._draw_stone(row, col, "black")

    def on_new_game(self):
        mode = self.mode_var.get()
        difficulty = self.diff_var.get()
        if self.controller:
            self.controller.start_new_game(mode=mode, difficulty=difficulty)
        else:
            print(f"New Game clicked | Mode: {mode} | Difficulty: {difficulty}")
            self.draw_board()

    def on_save(self):
        if self.controller:
            self.controller.save_session()
        else:
            print("Save clicked")

    def on_load(self):
        if self.controller:
            self.controller.load_session()
        else:
            print("Load clicked")
    pass
