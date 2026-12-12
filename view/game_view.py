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

    _DIFFICULTY_PRESETS = {
        "Easy": (1, 5.0),
        "Medium": (2, 20.0),
        "Hard": (3, 120.0),
    }

    def __init__(self, root, controller=None):
        self.root = root
        self.controller = controller
        self.root.title("Pente AI Game")
        self.root.resizable(True, True)
        self.root.minsize(920, 680)

        # Board geometry and state
        self.board_size = 19
        self._canvas_side = 640
        self.cell_size = 32.0
        self.margin = 36.0
        self.stone_radius = 13.0
        self._recalculate_board_geometry(self._canvas_side)
        self._current_grid = None
        self._last_move = None
        self._updating_difficulty_fields = False
        self._updating_history_list = False

        
        top_frame = tk.Frame(self.root, pady=8, padx=10, bg="#f0f0f0")
        top_frame.pack(fill=tk.X)

        
        tk.Label(top_frame, text="Mode:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="PvAI")
        tk.OptionMenu(top_frame, self.mode_var, "PvP", "PvAI", "AIvAI").pack(side=tk.LEFT, padx=(2, 8))

        # AI Difficulty & Minimax parameters
        tk.Label(top_frame, text="Difficulty:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.diff_var = tk.StringVar(value="Medium")
        tk.OptionMenu(
            top_frame, self.diff_var, "Easy", "Medium", "Hard", "Custom"
        ).pack(side=tk.LEFT, padx=(2, 8))

        default_depth, default_time = self._DIFFICULTY_PRESETS["Medium"]
        tk.Label(top_frame, text="Depth:", bg="#f0f0f0").pack(side=tk.LEFT)
        self.depth_var = tk.StringVar(value=str(default_depth))
        self.depth_spinbox = tk.Spinbox(
            top_frame,
            from_=1,
            to=30,
            increment=1,
            width=4,
            textvariable=self.depth_var,
        )
        self.depth_spinbox.pack(side=tk.LEFT, padx=(2, 8))

        tk.Label(top_frame, text="Time (s):", bg="#f0f0f0").pack(side=tk.LEFT)
        self.time_limit_var = tk.StringVar(value=f"{default_time:g}")
        self.time_limit_spinbox = tk.Spinbox(
            top_frame,
            from_=0.5,
            to=100000.0,
            increment=0.5,
            width=6,
            textvariable=self.time_limit_var,
        )
        self.time_limit_spinbox.pack(side=tk.LEFT, padx=(2, 10))

        self.diff_var.trace_add("write", self._on_difficulty_change)
        self.depth_var.trace_add("write", self._on_param_change)
        self.time_limit_var.trace_add("write", self._on_param_change)

        
        self.color_var = tk.StringVar(value="White")
        self.color_button = tk.Button(
            top_frame, text="Play: White", command=self.on_toggle_color
        )
        self.color_button.pack(side=tk.LEFT, padx=(0, 10))

        
        tk.Button(top_frame, text="New Game", command=self.on_new_game).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Save", command=self.on_save).pack(side=tk.LEFT, padx=3)
        tk.Button(top_frame, text="Load", command=self.on_load).pack(side=tk.LEFT, padx=3)
        self.undo_button = tk.Button(
            top_frame, text="Undo", command=self.on_undo, state=tk.DISABLED
        )
        self.undo_button.pack(side=tk.LEFT, padx=3)
        self.pause_button = tk.Button(
            top_frame, text="Pause", command=self.on_pause, state=tk.DISABLED
        )
        self.pause_button.pack(side=tk.LEFT, padx=3)

        
        ai_frame = tk.Frame(self.root, pady=4, padx=10, bg="#f0f0f0")
        ai_frame.pack(fill=tk.X)

        heuristic_labels = [_LABEL_PATTERN, _LABEL_POTENTIAL]
        default_label = _LABEL_PATTERN
        second_label = _LABEL_POTENTIAL

        
        self.pvai_heur_label = tk.Label(ai_frame, text="AI Heuristic:", bg="#f0f0f0")
        self.heuristic_var = tk.StringVar(value=default_label)
        self.heuristic_menu = tk.OptionMenu(ai_frame, self.heuristic_var, *heuristic_labels)

        
        self.white_heur_label = tk.Label(ai_frame, text="White AI:", bg="#f0f0f0")
        self.white_heuristic_var = tk.StringVar(value=default_label)
        self.white_heuristic_menu = tk.OptionMenu(ai_frame, self.white_heuristic_var, *heuristic_labels)

        self.black_heur_label = tk.Label(ai_frame, text="Black AI:", bg="#f0f0f0")
        self.black_heuristic_var = tk.StringVar(value=second_label)
        self.black_heuristic_menu = tk.OptionMenu(ai_frame, self.black_heuristic_var, *heuristic_labels)

        self.mode_var.trace_add("write", self._on_mode_change)
        self._on_mode_change()

        
        status_frame = tk.Frame(self.root, pady=6, padx=10, bg="#e4e4e4")
        status_frame.pack(fill=tk.X)

        self.turn_label = tk.Label(
            status_frame, text="Turn: White", font=("Arial", 11, "bold"), bg="#e4e4e4"
        )
        self.turn_label.pack(side=tk.LEFT)

        self.captures_label = tk.Label(
            status_frame, text="Captured Pairs - Black: 0 | White: 0", font=("Arial", 10), bg="#e4e4e4"
        )
        self.captures_label.pack(side=tk.RIGHT)

        
        content_frame = tk.Frame(self.root, bg="#f0f0f0")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        
        self.board_frame = tk.Frame(content_frame, bg="#f0f0f0")
        self.board_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.board_frame.bind("<Configure>", self._on_board_frame_configure)

        self.canvas = tk.Canvas(
            self.board_frame,
            width=self._canvas_side,
            height=self._canvas_side,
            bg="#DEB887",
            highlightthickness=0,
        )
        self.canvas.pack(expand=True)

        
        history_frame = tk.Frame(content_frame, bg="#f0f0f0", width=250)
        history_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        history_frame.pack_propagate(False)

        tk.Label(
            history_frame, text="Move History", font=("Arial", 11, "bold"), bg="#f0f0f0"
        ).pack(anchor=tk.W, pady=(0, 4))

        list_container = tk.Frame(history_frame, bg="#f0f0f0")
        list_container.pack(fill=tk.BOTH, expand=True)

        history_scroll = tk.Scrollbar(list_container, orient=tk.VERTICAL)
        self.history_listbox = tk.Listbox(
            list_container,
            yscrollcommand=history_scroll.set,
            font=("Consolas", 10),
            activestyle="none",
            exportselection=False,
        )
        history_scroll.config(command=self.history_listbox.yview)
        history_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.history_listbox.bind("<<ListboxSelect>>", self._on_history_select)

        nav_frame = tk.Frame(history_frame, bg="#f0f0f0")
        nav_frame.pack(fill=tk.X, pady=(6, 4))

        self.prev_button = tk.Button(
            nav_frame, text="<", command=self.on_previous_move, state=tk.DISABLED
        )
        self.prev_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))

        self.next_button = tk.Button(
            nav_frame, text=">", command=self.on_next_move, state=tk.DISABLED
        )
        self.next_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 0))

        self.back_live_button = tk.Button(
            history_frame,
            text="Back to Live Game",
            command=self.on_back_to_live_game,
            state=tk.DISABLED,
        )
        self.back_live_button.pack(fill=tk.X)

      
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

    def _recalculate_board_geometry(self, side: int) -> None:
        """Compute cell size, margin, and stone radius for a square canvas of the given side."""
        self.cell_size = side / (self.board_size + 1.4)
        self.margin = (side - self.cell_size * (self.board_size - 1)) / 2.0
        self.stone_radius = self.cell_size * 0.41

    def _on_board_frame_configure(self, event) -> None:
        """Resize and redraw the square board canvas when the window is resized or maximized."""
        side = max(280, min(event.width, event.height))
        if side == self._canvas_side:
            return
        self._canvas_side = side
        self.canvas.config(width=side, height=side)
        self._recalculate_board_geometry(side)
        self._redraw_current_state()

    def draw_board(self):
        """Draws the 19x19 grid lines, 4-sided coordinate labels, and traditional Pente star points."""
        self.canvas.delete("all")
        end_pos = self.margin + self.cell_size * (self.board_size - 1)

        # Vertical and horizontal lines.
        for i in range(self.board_size):
            pos = self.margin + i * self.cell_size
            self.canvas.create_line(self.margin, pos, end_pos, pos, fill="#333333")
            self.canvas.create_line(pos, self.margin, pos, end_pos, fill="#333333")

        
        font_size = max(8, int(self.cell_size * 0.34))
        label_font = ("Arial", font_size, "bold")
        label_offset = self.stone_radius + (self.margin - self.stone_radius) * 0.52
        for i in range(self.board_size):
            pos = self.margin + i * self.cell_size
            col_label = chr(ord("A") + i)
            row_label = str(self.board_size - i)
            self.canvas.create_text(
                pos, self.margin - label_offset, text=col_label, font=label_font, fill="#2c2c2c"
            )
            self.canvas.create_text(
                pos, end_pos + label_offset, text=col_label, font=label_font, fill="#2c2c2c"
            )
            self.canvas.create_text(
                self.margin - label_offset, pos, text=row_label, font=label_font, fill="#2c2c2c"
            )
            self.canvas.create_text(
                end_pos + label_offset, pos, text=row_label, font=label_font, fill="#2c2c2c"
            )

        
        dot_r = max(2.5, self.cell_size * 0.1)
        star_points = [(3, 3), (3, 15), (9, 9), (15, 3), (15, 15)]
        for r, c in star_points:
            x = self.margin + c * self.cell_size
            y = self.margin + r * self.cell_size
            self.canvas.create_oval(x - dot_r, y - dot_r, x + dot_r, y + dot_r, fill="#333333")

    def update_board(self, grid, last_move=None):
        """
        Redraws the board and places stones based on a 19x19 2D list/grid,
        highlighting the last played stone if provided.
        """
        self._current_grid = grid
        self._last_move = last_move
        self._redraw_current_state()

    def _redraw_current_state(self):
        """Redraw the board grid, stored stones, and last-move indicator."""
        self.draw_board()
        if self._current_grid is None:
            return
        for row in range(self.board_size):
            for col in range(self.board_size):
                cell = str(self._current_grid[row][col]).upper()
                if "BLACK" in cell:
                    self._draw_stone(row, col, "black")
                elif "WHITE" in cell:
                    self._draw_stone(row, col, "white")

        if self._last_move is not None:
            lr = self._last_move.get_row()
            lc = self._last_move.get_col()
            if 0 <= lr < self.board_size and 0 <= lc < self.board_size:
                cell = str(self._current_grid[lr][lc]).upper()
                if "BLACK" in cell:
                    self._draw_last_move_indicator(lr, lc, "black")
                elif "WHITE" in cell:
                    self._draw_last_move_indicator(lr, lc, "white")

    def _draw_last_move_indicator(self, row, col, stone_color):
        """Draw a contrasting marker on the most recently played stone."""
        x = self.margin + col * self.cell_size
        y = self.margin + row * self.cell_size
        r = max(3.0, self.stone_radius * 0.32)
        outline = "#ffffff" if stone_color == "black" else "#111111"
        self.canvas.create_oval(
            x - r,
            y - r,
            x + r,
            y + r,
            fill="#ff3b30",
            outline=outline,
            width=1.2,
            tags="last_move_marker",
        )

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
            text=f"Captured Pairs - \u25cf Black: {black_captures} | \u25cb White: {white_captures}"
        )

    def update_move_history(self, history, active_index=None, is_viewing_history=False):
        """Refresh the move history listbox and navigation button states."""
        self._updating_history_list = True
        try:
            self.history_listbox.delete(0, tk.END)
            prev_black_caps = 0
            prev_white_caps = 0
            for idx, entry in enumerate(history):
                move = entry["move"]
                is_black = entry["color"] == Stone.BLACK
                color = "Black" if is_black else "White"
                dot = "\u25cf" if is_black else "\u25cb"
                coord = f"{chr(ord('A') + move.get_col())}{self.board_size - move.get_row()}"

                cur_black_caps = entry.get("black_captures", prev_black_caps)
                cur_white_caps = entry.get("white_captures", prev_white_caps)
                if "captured_pairs" in entry:
                    captured_pairs = entry["captured_pairs"]
                else:
                    captured_pairs = (
                        (cur_black_caps - prev_black_caps)
                        if is_black
                        else (cur_white_caps - prev_white_caps)
                    )
                prev_black_caps = cur_black_caps
                prev_white_caps = cur_white_caps

                cap_suffix = f" [Capture x{captured_pairs}]" if captured_pairs > 0 else ""
                self.history_listbox.insert(
                    tk.END, f"{idx + 1:>2}. {dot} {color:<5} {coord:<3}{cap_suffix}"
                )

            if active_index is not None and 0 <= active_index < len(history):
                self.history_listbox.selection_set(active_index)
                self.history_listbox.see(active_index)
            elif history:
                self.history_listbox.see(len(history) - 1)
        finally:
            self._updating_history_list = False

        has_history = len(history) > 0
        can_prev = has_history and (active_index is None or active_index > 0)
        can_next = is_viewing_history and has_history
        self.prev_button.config(state=tk.NORMAL if can_prev else tk.DISABLED)
        self.next_button.config(state=tk.NORMAL if can_next else tk.DISABLED)
        self.back_live_button.config(state=tk.NORMAL if is_viewing_history else tk.DISABLED)

    def _on_history_select(self, _event=None):
        """Load the selected historical move in read-only preview mode."""
        if self._updating_history_list or self.controller is None:
            return
        selection = self.history_listbox.curselection()
        if not selection:
            return
        if hasattr(self.controller, "view_history_move"):
            self.controller.view_history_move(int(selection[0]))

    def on_previous_move(self):
        """Step one move backward in move history."""
        if self.controller and hasattr(self.controller, "view_previous_move"):
            self.controller.view_previous_move()

    def on_next_move(self):
        """Step one move forward in move history."""
        if self.controller and hasattr(self.controller, "view_next_move"):
            self.controller.view_next_move()

    def on_back_to_live_game(self):
        """Return from history preview mode to the live game."""
        if self.controller and hasattr(self.controller, "back_to_live_game"):
            self.controller.back_to_live_game()

    def update_controls_state(self, can_undo=False, is_paused=False, can_pause=True):
        """Synchronize Undo and Pause/Resume button states and labels."""
        self.undo_button.config(state=tk.NORMAL if can_undo else tk.DISABLED)
        self.pause_button.config(
            text="Resume" if is_paused else "Pause",
            state=tk.NORMAL if can_pause else tk.DISABLED,
        )

    def on_undo(self):
        """Undo the last move via the controller."""
        if self.controller and hasattr(self.controller, "undo_move"):
            self.controller.undo_move()

    def on_pause(self):
        """Pause or resume the game and AI engine via the controller."""
        if self.controller and hasattr(self.controller, "toggle_pause"):
            self.controller.toggle_pause()

    def show_message(self, title, message):
        """Displays a popup box (useful for win announcements or invalid moves)."""
        messagebox.showinfo(title, message)

    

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

        
        if 0 <= row < self.board_size and 0 <= col < self.board_size:
            if self.controller:
                if (
                    hasattr(self.controller, "can_play_at")
                    and self.controller.can_play_at(row, col)
                ):
                    turn_text = self.turn_label.cget("text").upper()
                    stone_color = "black" if "BLACK" in turn_text else "white"
                    self.canvas.delete("hover_marker")
                    self.canvas.delete("last_move_marker")
                    self._draw_stone(row, col, stone_color)
                    self._draw_last_move_indicator(row, col, stone_color)
                    self.canvas.update_idletasks()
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
        depth=None,
        time_limit=None,
    ):
        """Synchronize top-bar controls to match a loaded game state."""
        self.mode_var.set(mode)
        self._updating_difficulty_fields = True
        try:
            if difficulty is not None:
                self.diff_var.set(difficulty)
            if depth is not None:
                self.depth_var.set(str(depth))
            if time_limit is not None:
                self.time_limit_var.set(f"{float(time_limit):g}")
        finally:
            self._updating_difficulty_fields = False
        if human_color is not None:
            self.color_var.set(human_color)
            self.color_button.config(text=f"Play: {human_color}")
        if heuristic is not None:
            self.heuristic_var.set(self._evaluator_to_label(heuristic))
        if white_heuristic is not None:
            self.white_heuristic_var.set(self._evaluator_to_label(white_heuristic))
        if black_heuristic is not None:
            self.black_heuristic_var.set(self._evaluator_to_label(black_heuristic))

    def _on_difficulty_change(self, *_args):
        """Apply preset depth and time limit when a non-custom difficulty is selected."""
        if self._updating_difficulty_fields:
            return
        difficulty = self.diff_var.get()
        if difficulty in self._DIFFICULTY_PRESETS:
            depth, time_limit = self._DIFFICULTY_PRESETS[difficulty]
            self._updating_difficulty_fields = True
            try:
                self.depth_var.set(str(depth))
                self.time_limit_var.set(f"{time_limit:g}")
            finally:
                self._updating_difficulty_fields = False

    def _on_param_change(self, *_args):
        """Switch difficulty to Custom when depth or time limit is edited manually."""
        if self._updating_difficulty_fields:
            return
        if self.diff_var.get() != "Custom":
            self._updating_difficulty_fields = True
            try:
                self.diff_var.set("Custom")
            finally:
                self._updating_difficulty_fields = False

    def get_selected_depth(self) -> int:
        """Return the configured minimax search depth (>= 1)."""
        try:
            return max(1, int(self.depth_var.get()))
        except (ValueError, tk.TclError):
            preset = self._DIFFICULTY_PRESETS.get(self.diff_var.get(), (2, 2.0))
            return preset[0]

    def get_selected_time_limit(self) -> float:
        """Return the configured minimax time limit in seconds (>= 0.1)."""
        try:
            return max(0.1, float(self.time_limit_var.get()))
        except (ValueError, tk.TclError):
            preset = self._DIFFICULTY_PRESETS.get(self.diff_var.get(), (2, 2.0))
            return preset[1]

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
        depth = self.get_selected_depth()
        time_limit = self.get_selected_time_limit()
        if self.controller:
            self.controller.start_new_game(
                mode=mode,
                difficulty=difficulty,
                human_color=self.get_selected_color(),
                heuristic=self.get_selected_heuristic(),
                white_heuristic=self.get_selected_white_heuristic(),
                black_heuristic=self.get_selected_black_heuristic(),
                depth=depth,
                time_limit=time_limit,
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
