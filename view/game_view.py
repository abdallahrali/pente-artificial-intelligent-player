"""Tkinter board and HUD view for Pente."""
import tkinter as tk
from tkinter import messagebox

from model.board_representation.stone import Stone
from service.ai_engine.heuristic_evaluator import HeuristicEvaluator
from service.ai_engine.pattern_heuristic_evaluator import PatternHeuristicEvaluator
from service.ai_engine.potential_heuristic_evaluator import PotentialHeuristicEvaluator

_LABEL_PATTERN = "Pattern Table"
_LABEL_POTENTIAL = "Potential & Positional"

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

        # (PvP vs PvAI vs AIvAI)
        tk.Label(top_frame, text="Mode:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="PvAI")
        tk.OptionMenu(top_frame, self.mode_var, "PvP", "PvAI", "AIvAI").pack(side=tk.LEFT, padx=(2, 10))

        # AI Difficulty
        tk.Label(top_frame, text="Difficulty:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.diff_var = tk.StringVar(value="Medium")
        tk.OptionMenu(top_frame, self.diff_var, "Easy", "Medium", "Hard").pack(side=tk.LEFT, padx=(2, 10))

        # Human Stone Color (PvAI)
        self.color_var = tk.StringVar(value="White")
        self.color_button = tk.Button(
            top_frame, text="Play: White", command=self.on_toggle_color
        )
        self.color_button.pack(side=tk.LEFT, padx=(0, 10))

        # Action Buttons
        tk.Button(top_frame, text="New Game", command=self.on_new_game).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Save", command=self.on_save).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Load", command=self.on_load).pack(side=tk.LEFT, padx=3)

        # --- AI HEURISTIC SELECTION BAR ---
        ai_frame = tk.Frame(self.root, pady=4, padx=10, bg="#f0f0f0")
        ai_frame.pack(fill=tk.X)

        heuristic_labels = [_LABEL_PATTERN, _LABEL_POTENTIAL]
        default_label = _LABEL_PATTERN
        second_label = _LABEL_POTENTIAL

        # PvAI single heuristic selector
        self.pvai_heur_label = tk.Label(ai_frame, text="AI Heuristic:", bg="#f0f0f0")
        self.heuristic_var = tk.StringVar(value=default_label)
        self.heuristic_menu = tk.OptionMenu(ai_frame, self.heuristic_var, *heuristic_labels)

        # AIvAI independent White/Black heuristic selectors
        self.white_heur_label = tk.Label(ai_frame, text="White AI:", bg="#f0f0f0")
        self.white_heuristic_var = tk.StringVar(value=default_label)
        self.white_heuristic_menu = tk.OptionMenu(ai_frame, self.white_heuristic_var, *heuristic_labels)

        self.black_heur_label = tk.Label(ai_frame, text="Black AI:", bg="#f0f0f0")
        self.black_heuristic_var = tk.StringVar(value=second_label)
        self.black_heuristic_menu = tk.OptionMenu(ai_frame, self.black_heuristic_var, *heuristic_labels)

        self.mode_var.trace_add("write", self._on_mode_change)
        self._on_mode_change()

        # --- STATUS & CAPTURED PAIRS BAR ---
        status_frame = tk.Frame(self.root, pady=6, padx=10, bg="#e4e4e4")
        status_frame.pack(fill=tk.X)

        self.turn_label = tk.Label(
            status_frame, text="Turn: White", font=("Arial", 11, "bold"), bg="#e4e4e4"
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
        self.canvas.bind("<Motion>", self.on_canvas_hover)
        self.canvas.bind("<Leave>", self.on_canvas_leave)

  
        self.draw_board()

    def set_controller(self, controller):
        """Attach the controller and resume the last saved game if available."""
        self.controller = controller
        if hasattr(controller, "initialize_session"):
            controller.initialize_session()
        else:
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

    def on_canvas_hover(self, event):
        """Highlight the hovered intersection if the human player can play there."""
        self.canvas.delete("hover_marker")
        if self.controller is None or not hasattr(self.controller, "can_play_at"):
            return

        col = round((event.x - self.margin) / self.cell_size)
        row = round((event.y - self.margin) / self.cell_size)

        if 0 <= row < self.board_size and 0 <= col < self.board_size:
            if self.controller.can_play_at(row, col):
                x = self.margin + col * self.cell_size
                y = self.margin + row * self.cell_size
                r = self.stone_radius
                self.canvas.create_oval(
                    x - r,
                    y - r,
                    x + r,
                    y + r,
                    outline="#202020",
                    width=2,
                    tags="hover_marker",
                )

    def on_canvas_leave(self, _event):
        """Clear the hover marker when the cursor leaves the board."""
        self.canvas.delete("hover_marker")

    def on_canvas_click(self, event):
        """Converts pixel (x, y) click into grid (row, col) and notifies controller."""
        col = round((event.x - self.margin) / self.cell_size)
        row = round((event.y - self.margin) / self.cell_size)

        # Ignore clicks outside the 19x19 boundaries
        if 0 <= row < self.board_size and 0 <= col < self.board_size:
            if self.controller:
                self.controller.handle_player_move(row, col)
            else:
                print(f"Can't find the controller.")

    def on_toggle_color(self):
        """Toggle the human player's stone color in PvAI mode and start a new game."""
        if (
            self.controller is not None
            and hasattr(self.controller, "has_active_moves")
            and self.controller.has_active_moves()
        ):
            confirmed = messagebox.askyesno(
                "Switch Color",
                "Switching color will start a new game. Continue?",
            )
            if not confirmed:
                return

        new_color = "Black" if self.color_var.get() == "White" else "White"
        self.color_var.set(new_color)
        self.color_button.config(text=f"Play: {new_color}")
        self.on_new_game()

    def sync_controls(
        self,
        mode,
        difficulty=None,
        human_color=None,
        heuristic=None,
        white_heuristic=None,
        black_heuristic=None,
    ):
        """Synchronize top-bar controls to match a loaded game state."""
        self.mode_var.set(mode)
        if difficulty is not None:
            self.diff_var.set(difficulty)
        if human_color is not None:
            self.color_var.set(human_color)
            self.color_button.config(text=f"Play: {human_color}")
        if heuristic is not None:
            self.heuristic_var.set(self._evaluator_to_label(heuristic))
        if white_heuristic is not None:
            self.white_heuristic_var.set(self._evaluator_to_label(white_heuristic))
        if black_heuristic is not None:
            self.black_heuristic_var.set(self._evaluator_to_label(black_heuristic))

    def _on_mode_change(self, *_args):
        """Update color toggle and AI heuristic selectors for the active mode."""
        mode = self.mode_var.get()
        self.color_button.config(state=tk.NORMAL if mode == "PvAI" else tk.DISABLED)

        for widget in (
            self.pvai_heur_label,
            self.heuristic_menu,
            self.white_heur_label,
            self.white_heuristic_menu,
            self.black_heur_label,
            self.black_heuristic_menu,
        ):
            widget.pack_forget()

        if mode == "AIvAI":
            self.white_heur_label.pack(side=tk.LEFT)
            self.white_heuristic_menu.config(state=tk.NORMAL)
            self.white_heuristic_menu.pack(side=tk.LEFT, padx=(2, 12))
            self.black_heur_label.pack(side=tk.LEFT)
            self.black_heuristic_menu.config(state=tk.NORMAL)
            self.black_heuristic_menu.pack(side=tk.LEFT, padx=(2, 10))
        else:
            state = tk.NORMAL if mode == "PvAI" else tk.DISABLED
            self.pvai_heur_label.pack(side=tk.LEFT)
            self.heuristic_menu.config(state=state)
            self.heuristic_menu.pack(side=tk.LEFT, padx=(2, 10))

    @staticmethod
    def _evaluator_to_label(evaluator: HeuristicEvaluator | str) -> str:
        """Convert a HeuristicEvaluator instance or label to its UI display string."""
        if isinstance(evaluator, PotentialHeuristicEvaluator):
            return _LABEL_POTENTIAL
        if isinstance(evaluator, str) and evaluator == _LABEL_POTENTIAL:
            return _LABEL_POTENTIAL
        return _LABEL_PATTERN

    @staticmethod
    def _label_to_evaluator(label: str) -> HeuristicEvaluator:
        """Map a UI heuristic display label directly to a HeuristicEvaluator instance."""
        if label == _LABEL_POTENTIAL:
            return PotentialHeuristicEvaluator()
        return PatternHeuristicEvaluator()

    def get_selected_heuristic(self) -> HeuristicEvaluator:
        """Return the selected PvAI HeuristicEvaluator instance."""
        return self._label_to_evaluator(self.heuristic_var.get())

    def get_selected_white_heuristic(self) -> HeuristicEvaluator:
        """Return the selected White AI HeuristicEvaluator instance for AIvAI mode."""
        return self._label_to_evaluator(self.white_heuristic_var.get())

    def get_selected_black_heuristic(self) -> HeuristicEvaluator:
        """Return the selected Black AI HeuristicEvaluator instance for AIvAI mode."""
        return self._label_to_evaluator(self.black_heuristic_var.get())

    def get_selected_color(self) -> Stone:
        """Return the selected human stone color as a Stone enum."""
        return Stone.BLACK if self.color_var.get() == "Black" else Stone.WHITE

    def on_new_game(self):
        mode = self.mode_var.get()
        difficulty = self.diff_var.get()
        if self.controller:
            self.controller.start_new_game(
                mode=mode,
                difficulty=difficulty,
                human_color=self.get_selected_color(),
                heuristic=self.get_selected_heuristic(),
                white_heuristic=self.get_selected_white_heuristic(),
                black_heuristic=self.get_selected_black_heuristic(),
            )
        else:
            print(f"Can't find the controller")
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
