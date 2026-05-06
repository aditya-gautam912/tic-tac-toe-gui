from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Dict, List, Optional, Tuple

from ai_engine import TicTacToeAI
from game_logic import AppSettings, GameStats, RoundRecord, TicTacToeGame


class TicTacToeGUI:
    APP_DIR = Path(__file__).resolve().parent
    DATA_DIR = APP_DIR / "data"
    SAVES_DIR = DATA_DIR / "saves"
    SETTINGS_FILE = DATA_DIR / "settings.json"
    AUTOSAVE_FILE = SAVES_DIR / "autosave.json"
    ICON_FILE = APP_DIR / "assets" / "app_icon.ico"

    THEMES: Dict[str, Dict[str, str]] = {
        "dark": {
            "bg": "#111827",
            "panel": "#1f2937",
            "cell": "#273449",
            "hover": "#334155",
            "line": "#5eead4",
            "grid": "#475569",
            "text": "#f8fafc",
            "muted": "#94a3b8",
            "x": "#38bdf8",
            "o": "#fb7185",
            "accent": "#f59e0b",
            "success": "#10b981",
        },
        "light": {
            "bg": "#f3f4f6",
            "panel": "#ffffff",
            "cell": "#e5eef9",
            "hover": "#dbeafe",
            "line": "#0f766e",
            "grid": "#94a3b8",
            "text": "#0f172a",
            "muted": "#475569",
            "x": "#0284c7",
            "o": "#e11d48",
            "accent": "#d97706",
            "success": "#047857",
        },
    }

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.DATA_DIR.mkdir(exist_ok=True)
        self.SAVES_DIR.mkdir(exist_ok=True)

        self.game = TicTacToeGame()
        self.settings = self._load_settings()
        self.ai = TicTacToeAI()
        self.theme_name = self.settings.theme_name
        self.theme = self.THEMES[self.theme_name]

        self.root.title("Professional Tic-Tac-Toe")
        self.root.geometry("1220x760")
        self.root.minsize(980, 700)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        if self.ICON_FILE.exists():
            try:
                self.root.iconbitmap(default=str(self.ICON_FILE))
            except tk.TclError:
                pass

        self.game_mode = tk.StringVar(value=self.settings.game_mode)
        self.ai_difficulty = tk.StringVar(value=self.settings.ai_difficulty)
        self.turn_time_limit = tk.IntVar(value=self.settings.turn_time_limit)
        self.status_var = tk.StringVar()
        self.timer_var = tk.StringVar()
        self.score_var = tk.StringVar()
        self.stats_var = tk.StringVar()
        self.message_var = tk.StringVar()
        self.save_summary_var = tk.StringVar()
        self.replay_var = tk.StringVar(value="Replay idle")

        self.turn_after_id: Optional[str] = None
        self.ai_after_id: Optional[str] = None
        self.message_after_id: Optional[str] = None
        self.replay_after_id: Optional[str] = None

        self.hovered_cell: Optional[Tuple[int, int]] = None
        self.turn_seconds_left = self.turn_time_limit.get()
        self.animating = False
        self.round_recorded = False
        self.replay_record: Optional[RoundRecord] = None
        self.replay_step = 0
        self.replay_mode = False
        self.available_save_paths: List[Path] = []

        self._configure_styles()
        self._build_layout()
        self._bind_events()
        self._refresh_save_list()
        self._auto_resume_if_available()
        self._refresh_all()
        self._start_turn_timer()

    def _load_settings(self) -> AppSettings:
        if self.SETTINGS_FILE.exists():
            try:
                return AppSettings.from_dict(json.loads(self.SETTINGS_FILE.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError, ValueError, TypeError):
                pass
        return AppSettings()

    def _save_settings(self) -> None:
        payload = self.settings.as_dict()
        self.SETTINGS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _configure_styles(self) -> None:
        self.theme = self.THEMES[self.theme_name]
        self.root.configure(bg=self.theme["bg"])
        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure("Root.TFrame", background=self.theme["bg"])
        self.style.configure("Card.TFrame", background=self.theme["panel"])
        self.style.configure(
            "Title.TLabel",
            background=self.theme["bg"],
            foreground=self.theme["text"],
            font=("Segoe UI Semibold", 24),
        )
        self.style.configure(
            "Section.TLabel",
            background=self.theme["panel"],
            foreground=self.theme["text"],
            font=("Segoe UI Semibold", 12),
        )
        self.style.configure(
            "Body.TLabel",
            background=self.theme["panel"],
            foreground=self.theme["text"],
            font=("Segoe UI", 11),
        )
        self.style.configure(
            "Muted.TLabel",
            background=self.theme["panel"],
            foreground=self.theme["muted"],
            font=("Segoe UI", 10),
        )
        self.style.configure(
            "Status.TLabel",
            background=self.theme["panel"],
            foreground=self.theme["text"],
            font=("Segoe UI Semibold", 14),
        )
        self.style.configure(
            "Action.TButton",
            font=("Segoe UI Semibold", 10),
            padding=(10, 8),
            background=self.theme["cell"],
            foreground=self.theme["text"],
            borderwidth=0,
        )
        self.style.map(
            "Action.TButton",
            background=[("active", self.theme["hover"])],
            foreground=[("active", self.theme["text"])],
        )
        self.style.configure(
            "Accent.TButton",
            font=("Segoe UI Semibold", 10),
            padding=(10, 8),
            background=self.theme["accent"],
            foreground=self.theme["text"],
            borderwidth=0,
        )
        self.style.map(
            "Accent.TButton",
            background=[("active", self.theme["success"])],
            foreground=[("active", self.theme["text"])],
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=self.theme["cell"],
            background=self.theme["cell"],
            foreground=self.theme["text"],
            arrowcolor=self.theme["text"],
        )

    def _build_layout(self) -> None:
        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(0, weight=1)

        board_shell = ttk.Frame(self.root, padding=24, style="Card.TFrame")
        board_shell.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=20)
        board_shell.rowconfigure(1, weight=1)
        board_shell.columnconfigure(0, weight=1)

        header = ttk.Frame(board_shell, style="Card.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Tic-Tac-Toe", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.save_chip = ttk.Label(header, textvariable=self.save_summary_var, style="Muted.TLabel")
        self.save_chip.grid(row=0, column=1, sticky="e")

        self.board_canvas = tk.Canvas(
            board_shell,
            highlightthickness=0,
            bd=0,
            bg=self.theme["panel"],
            cursor="hand2",
        )
        self.board_canvas.grid(row=1, column=0, sticky="nsew")

        side_shell = ttk.Frame(self.root, style="Card.TFrame")
        side_shell.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)
        side_shell.columnconfigure(0, weight=1)
        side_shell.rowconfigure(0, weight=1)

        self.side_canvas = tk.Canvas(
            side_shell,
            highlightthickness=0,
            bd=0,
            bg=self.theme["panel"],
        )
        self.side_canvas.grid(row=0, column=0, sticky="nsew")

        self.side_scrollbar = ttk.Scrollbar(
            side_shell,
            orient="vertical",
            command=self.side_canvas.yview,
        )
        self.side_scrollbar.grid(row=0, column=1, sticky="ns")
        self.side_canvas.configure(yscrollcommand=self.side_scrollbar.set)

        side_panel = ttk.Frame(self.side_canvas, padding=18, style="Card.TFrame")
        self.side_canvas_window = self.side_canvas.create_window(
            (0, 0),
            window=side_panel,
            anchor="nw",
        )
        side_panel.columnconfigure(0, weight=1)
        side_panel.rowconfigure(3, weight=1)
        side_panel.rowconfigure(4, weight=1)

        def _sync_side_scrollregion(_event: tk.Event) -> None:
            self.side_canvas.configure(scrollregion=self.side_canvas.bbox("all"))

        def _resize_side_panel(_event: tk.Event) -> None:
            self.side_canvas.itemconfigure(self.side_canvas_window, width=self.side_canvas.winfo_width())

        side_panel.bind("<Configure>", _sync_side_scrollregion)
        self.side_canvas.bind("<Configure>", _resize_side_panel)
        self.side_canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

        top_card = ttk.Frame(side_panel, padding=4, style="Card.TFrame")
        top_card.grid(row=0, column=0, sticky="ew")
        top_card.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(top_card, textvariable=self.status_var, style="Status.TLabel")
        self.status_label.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        ttk.Label(top_card, textvariable=self.timer_var, style="Muted.TLabel").grid(
            row=1, column=0, sticky="ew"
        )
        ttk.Label(top_card, textvariable=self.score_var, style="Body.TLabel").grid(
            row=2, column=0, sticky="ew", pady=(8, 2)
        )
        ttk.Label(top_card, textvariable=self.stats_var, style="Muted.TLabel").grid(
            row=3, column=0, sticky="ew"
        )
        ttk.Label(top_card, textvariable=self.message_var, style="Muted.TLabel", wraplength=340).grid(
            row=4, column=0, sticky="ew", pady=(8, 0)
        )

        controls = ttk.LabelFrame(side_panel, text="Controls", padding=12)
        controls.grid(row=1, column=0, sticky="ew", pady=(12, 10))
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=1)

        ttk.Label(controls, text="Mode", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        mode_box = ttk.Combobox(
            controls,
            textvariable=self.game_mode,
            values=["Human vs Human", "Human vs AI"],
            state="readonly",
        )
        mode_box.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(4, 8))
        mode_box.bind("<<ComboboxSelected>>", lambda _event: self._on_mode_change())

        ttk.Label(controls, text="AI Difficulty", style="Muted.TLabel").grid(row=0, column=1, sticky="w")
        difficulty_box = ttk.Combobox(
            controls,
            textvariable=self.ai_difficulty,
            values=["Easy", "Medium", "Hard"],
            state="readonly",
        )
        difficulty_box.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(4, 8))
        difficulty_box.bind("<<ComboboxSelected>>", lambda _event: self._persist_ui_settings())

        button_specs = [
            ("Restart Round", self.restart_round, "Action.TButton"),
            ("Reset Scoreboard", lambda: self.restart_round(reset_scores=True), "Action.TButton"),
            ("Undo Move", self.undo_move, "Action.TButton"),
            ("Theme Toggle", self.toggle_theme, "Action.TButton"),
            ("Settings", self.open_settings_dialog, "Accent.TButton"),
        ]
        for index, (label, command, style_name) in enumerate(button_specs, start=2):
            ttk.Button(controls, text=label, command=command, style=style_name).grid(
                row=index, column=0, columnspan=2, sticky="ew", pady=3
            )

        save_frame = ttk.LabelFrame(side_panel, text="Save States", padding=12)
        save_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        save_frame.columnconfigure(0, weight=1)
        save_frame.rowconfigure(1, weight=1)
        ttk.Label(
            save_frame,
            text="Autosave is maintained on close and after finished rounds when enabled.",
            style="Muted.TLabel",
            wraplength=330,
        ).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.save_listbox = tk.Listbox(
            save_frame,
            height=5,
            activestyle="none",
            selectmode=tk.SINGLE,
            bg=self.theme["cell"],
            fg=self.theme["text"],
            highlightthickness=0,
            selectbackground=self.theme["accent"],
            selectforeground=self.theme["text"],
            bd=0,
        )
        self.save_listbox.grid(row=1, column=0, sticky="nsew")
        save_actions = ttk.Frame(save_frame, style="Card.TFrame")
        save_actions.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        save_actions.columnconfigure((0, 1), weight=1)
        ttk.Button(save_actions, text="Quick Save", command=self.quick_save, style="Action.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(save_actions, text="Save As", command=self.save_game_as, style="Action.TButton").grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )
        ttk.Button(save_actions, text="Load Selected", command=self.load_selected_save, style="Action.TButton").grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=(6, 0)
        )
        ttk.Button(save_actions, text="Delete Selected", command=self.delete_selected_save, style="Action.TButton").grid(
            row=1, column=1, sticky="ew", padx=(4, 0), pady=(6, 0)
        )

        history_frame = ttk.LabelFrame(side_panel, text="Match History & Replay", padding=12)
        history_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 0))
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(1, weight=1)
        ttk.Label(history_frame, textvariable=self.replay_var, style="Muted.TLabel").grid(
            row=0, column=0, sticky="ew", pady=(0, 8)
        )
        self.history_listbox = tk.Listbox(
            history_frame,
            height=8,
            activestyle="none",
            selectmode=tk.SINGLE,
            bg=self.theme["cell"],
            fg=self.theme["text"],
            highlightthickness=0,
            selectbackground=self.theme["accent"],
            selectforeground=self.theme["text"],
            bd=0,
        )
        self.history_listbox.grid(row=1, column=0, sticky="nsew")
        replay_actions = ttk.Frame(history_frame, style="Card.TFrame")
        replay_actions.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        replay_actions.columnconfigure((0, 1, 2), weight=1)
        ttk.Button(replay_actions, text="Play", command=self.start_replay, style="Action.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(replay_actions, text="Step Back", command=self.replay_step_back, style="Action.TButton").grid(
            row=0, column=1, sticky="ew", padx=4
        )
        ttk.Button(replay_actions, text="Step Forward", command=self.replay_step_forward, style="Action.TButton").grid(
            row=0, column=2, sticky="ew", padx=(4, 0)
        )
        ttk.Button(replay_actions, text="Exit Replay", command=self.exit_replay, style="Action.TButton").grid(
            row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0)
        )

    def _on_mousewheel(self, event: tk.Event) -> None:
        if not hasattr(self, "side_canvas"):
            return
        widget = self.root.winfo_containing(event.x_root, event.y_root)
        if widget is None:
            return
        current = widget
        while current is not None:
            if current == self.side_canvas:
                self.side_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
                return
            current = getattr(current, "master", None)

    def _bind_events(self) -> None:
        self.board_canvas.bind("<Configure>", lambda _event: self._draw_board())
        self.board_canvas.bind("<Motion>", self._on_hover)
        self.board_canvas.bind("<Leave>", self._on_leave)
        self.board_canvas.bind("<Button-1>", self._on_click)

    def _refresh_all(self) -> None:
        self._update_labels()
        self._refresh_history_list()
        self._draw_board()

    def _persist_ui_settings(self) -> None:
        self.settings.theme_name = self.theme_name
        self.settings.game_mode = self.game_mode.get()
        self.settings.ai_difficulty = self.ai_difficulty.get()
        self.settings.turn_time_limit = self.turn_time_limit.get()
        self._save_settings()

    def _cell_geometry(self) -> Tuple[float, float, float]:
        width = max(360, self.board_canvas.winfo_width())
        height = max(360, self.board_canvas.winfo_height())
        board_size = min(width, height) - 36
        start_x = (width - board_size) / 2
        start_y = (height - board_size) / 2
        return start_x, start_y, board_size / 3

    def _draw_board(self) -> None:
        canvas = self.board_canvas
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        canvas.configure(bg=self.theme["panel"])
        canvas.create_rectangle(0, 0, width, height, fill=self.theme["panel"], outline="")

        start_x, start_y, cell = self._cell_geometry()
        for row in range(3):
            for col in range(3):
                x1 = start_x + col * cell
                y1 = start_y + row * cell
                x2 = x1 + cell
                y2 = y1 + cell
                fill = self.theme["cell"]
                if self.hovered_cell == (row, col) and not self._active_board()[row][col] and not self.replay_mode:
                    fill = self.theme["hover"]
                if not self.replay_mode and (row, col) in self.game.winning_cells:
                    fill = self.theme["accent"]
                canvas.create_rectangle(x1 + 7, y1 + 7, x2 - 7, y2 - 7, fill=fill, outline="")
                symbol = self._active_board()[row][col]
                if symbol:
                    self._draw_symbol(symbol, x1, y1, x2, y2)

        for offset in (1, 2):
            axis = start_x + offset * cell
            canvas.create_line(axis, start_y, axis, start_y + cell * 3, fill=self.theme["grid"], width=4)
            axis_y = start_y + offset * cell
            canvas.create_line(start_x, axis_y, start_x + cell * 3, axis_y, fill=self.theme["grid"], width=4)

        if not self.replay_mode and self.game.winning_cells:
            if self.settings.highlight_animation and not self.animating:
                self._animate_winning_line()
            else:
                self._draw_winning_line(progress=1.0)

    def _draw_symbol(self, symbol: str, x1: float, y1: float, x2: float, y2: float) -> None:
        font_size = max(24, int((x2 - x1) * 0.38))
        color = self.theme["x"] if symbol == "X" else self.theme["o"]
        self.board_canvas.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text=symbol,
            fill=color,
            font=("Segoe UI Black", font_size),
        )

    def _draw_winning_line(self, progress: float) -> None:
        start_x, start_y, cell = self._cell_geometry()
        first_row, first_col = self.game.winning_cells[0]
        last_row, last_col = self.game.winning_cells[-1]
        x1 = start_x + first_col * cell + cell / 2
        y1 = start_y + first_row * cell + cell / 2
        x2 = start_x + last_col * cell + cell / 2
        y2 = start_y + last_row * cell + cell / 2
        current_x = x1 + (x2 - x1) * progress
        current_y = y1 + (y2 - y1) * progress
        self.board_canvas.create_line(
            x1,
            y1,
            current_x,
            current_y,
            fill=self.theme["line"],
            width=10,
            capstyle=tk.ROUND,
            tags="win_line",
        )

    def _animate_winning_line(self, step: int = 0) -> None:
        self.animating = True
        self.board_canvas.delete("win_line")
        progress = min(1.0, step / 8)
        self._draw_winning_line(progress)
        if progress < 1.0:
            self.root.after(40, lambda: self._animate_winning_line(step + 1))
        else:
            self.animating = False

    def _active_board(self) -> List[List[str]]:
        if self.replay_mode and self.replay_record is not None:
            return self.replay_record.board_after_moves(self.replay_step)
        return self.game.board

    def _update_labels(self) -> None:
        if self.replay_mode and self.replay_record is not None:
            self.status_var.set(f"Replay Round {self.replay_record.round_number}")
            self.timer_var.set(f"Replay move {self.replay_step}/{len(self.replay_record.moves)}")
        else:
            x_name = "Player X"
            o_name = "AI (O)" if self.game_mode.get() == "Human vs AI" else "Player O"
            self.status_var.set(self.game.status_text(x_name=x_name, o_name=o_name))
            self.timer_var.set(f"Turn timer: {self.turn_seconds_left}s")

        stats = self.game.stats
        total_rounds = stats.x_wins + stats.o_wins + stats.draws
        self.score_var.set(f"Score  X: {stats.x_wins}   O: {stats.o_wins}")
        self.stats_var.set(f"Draws: {stats.draws}   Total rounds: {total_rounds}")

    def _on_hover(self, event: tk.Event) -> None:
        if self.replay_mode:
            return
        cell = self._event_to_cell(event.x, event.y)
        if cell != self.hovered_cell:
            self.hovered_cell = cell
            self._draw_board()

    def _on_leave(self, _event: tk.Event) -> None:
        self.hovered_cell = None
        self._draw_board()

    def _on_click(self, event: tk.Event) -> None:
        if self.replay_mode or self._is_ai_turn():
            return
        cell = self._event_to_cell(event.x, event.y)
        if cell is not None:
            self._handle_move(*cell)

    def _event_to_cell(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        start_x, start_y, cell = self._cell_geometry()
        if not (start_x <= x <= start_x + cell * 3 and start_y <= y <= start_y + cell * 3):
            return None
        return int((y - start_y) // cell), int((x - start_x) // cell)

    def _handle_move(self, row: int, col: int) -> None:
        if not self.game.make_move(row, col):
            return

        self.round_recorded = False
        self._play_sound()
        self.turn_seconds_left = self.turn_time_limit.get()
        self._update_labels()
        self._draw_board()

        if self.game.winner or self.game.is_draw:
            self._cancel_ai_turn()
            self._record_completed_round()
            if self.settings.auto_save:
                self.save_game(self.AUTOSAVE_FILE, announce=False)
            return

        if self._is_ai_turn():
            self._schedule_ai_turn()

    def _record_completed_round(self) -> None:
        if self.round_recorded:
            return
        record = self.game.finish_round(self.game_mode.get(), self.ai_difficulty.get())
        if record is not None:
            self.round_recorded = True
            self.replay_var.set(
                f"Latest: Round {record.round_number} | {record.outcome_label} | {record.timestamp}"
            )
            self._refresh_history_list()

    def _schedule_ai_turn(self) -> None:
        self._cancel_ai_turn()
        self.ai_after_id = self.root.after(260, self._play_ai_turn)

    def _cancel_ai_turn(self) -> None:
        if self.ai_after_id:
            self.root.after_cancel(self.ai_after_id)
            self.ai_after_id = None

    def _play_ai_turn(self) -> None:
        self.ai_after_id = None
        move = self.ai.choose_move(self.game.board, self.ai_difficulty.get())
        if move:
            self._handle_move(*move)

    def _is_ai_turn(self) -> bool:
        return self.game_mode.get() == "Human vs AI" and self.game.current_player == "O"

    def _on_mode_change(self) -> None:
        self.exit_replay()
        self.restart_round(reset_scores=False)
        self._persist_ui_settings()

    def restart_round(self, reset_scores: bool = False) -> None:
        self.exit_replay()
        self._cancel_ai_turn()
        if reset_scores:
            self.game.stats = GameStats()
            self.game.round_history.clear()
            self.game.completed_rounds = 0
            self._flash_message("Scoreboard and history reset")
        self.game.reset_game()
        self.round_recorded = False
        self.hovered_cell = None
        self.turn_seconds_left = self.turn_time_limit.get()
        self.animating = False
        self._refresh_all()
        if self._is_ai_turn():
            self._schedule_ai_turn()

    def undo_move(self) -> None:
        if self.replay_mode:
            return
        self._cancel_ai_turn()
        if self.game_mode.get() == "Human vs AI":
            undone = self.game.undo_move()
            if undone is not None:
                self.game.undo_move()
        else:
            self.game.undo_move()
        self.round_recorded = False
        self.turn_seconds_left = self.turn_time_limit.get()
        self.animating = False
        self._refresh_all()

    def toggle_theme(self) -> None:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self._apply_settings_to_ui()
        self._flash_message(f"{self.theme_name.title()} theme enabled")

    def _start_turn_timer(self) -> None:
        self._cancel_turn_timer()
        self._tick_timer()

    def _cancel_turn_timer(self) -> None:
        if self.turn_after_id:
            self.root.after_cancel(self.turn_after_id)
            self.turn_after_id = None

    def _tick_timer(self) -> None:
        self._update_labels()
        if not self.replay_mode and not self.game.winner and not self.game.is_draw:
            self.turn_seconds_left -= 1
            if self.turn_seconds_left < 0:
                self._handle_timeout()
                self.turn_seconds_left = self.turn_time_limit.get()
        self.turn_after_id = self.root.after(1000, self._tick_timer)

    def _handle_timeout(self) -> None:
        moves = self.game.available_moves()
        if moves:
            self._handle_move(*moves[0])

    def _serialize_app_state(self) -> Dict[str, object]:
        payload = self.game.snapshot()
        self.settings.theme_name = self.theme_name
        self.settings.game_mode = self.game_mode.get()
        self.settings.ai_difficulty = self.ai_difficulty.get()
        self.settings.turn_time_limit = self.turn_time_limit.get()
        payload["settings"] = self.settings.as_dict()
        payload["turn_seconds_left"] = self.turn_seconds_left
        payload["saved_at"] = datetime.now().isoformat(timespec="seconds")
        payload["summary"] = {
            "mode": self.game_mode.get(),
            "difficulty": self.ai_difficulty.get(),
            "status": self.game.status_text(
                x_name="Player X",
                o_name="AI (O)" if self.game_mode.get() == "Human vs AI" else "Player O",
            ),
        }
        return payload

    def save_game(self, target_path: Path, announce: bool = True) -> None:
        target_path.write_text(json.dumps(self._serialize_app_state(), indent=2), encoding="utf-8")
        self._refresh_save_list()
        self.save_summary_var.set(f"Last save: {target_path.stem}")
        if announce:
            self._flash_message(f"Saved {target_path.stem}")

    def quick_save(self) -> None:
        self.save_game(self.AUTOSAVE_FILE)

    def save_game_as(self) -> None:
        name = simpledialog.askstring("Save Game", "Save name:", initialvalue="match_snapshot", parent=self.root)
        if not name:
            return
        safe_name = "".join(char if char.isalnum() or char in ("-", "_") else "_" for char in name).strip("_")
        if not safe_name:
            self._flash_message("Save cancelled: invalid name")
            return
        self.save_game(self.SAVES_DIR / f"{safe_name}.json")

    def load_selected_save(self) -> None:
        path = self._selected_save_path()
        if path is None:
            self._flash_message("Select a save file first")
            return
        self.load_game(path)

    def load_game(self, source_path: Path) -> None:
        try:
            payload = json.loads(source_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self._flash_message("Unable to load save file")
            return

        settings = AppSettings.from_dict(payload.get("settings", {}))
        stats = GameStats.from_dict(payload.get("stats", {}))
        history = [RoundRecord.from_dict(item) for item in payload.get("round_history", [])]
        self.settings = settings
        self.theme_name = settings.theme_name
        self.game_mode.set(settings.game_mode)
        self.ai_difficulty.set(settings.ai_difficulty)
        self.turn_time_limit.set(settings.turn_time_limit)
        self.turn_seconds_left = int(payload.get("turn_seconds_left", settings.turn_time_limit))
        self.game.set_board_state(
            board=payload.get("board", [["", "", ""], ["", "", ""], ["", "", ""]]),
            current_player=str(payload.get("current_player", "X")),
            stats=stats,
            round_history=history,
            completed_rounds=int(payload.get("completed_rounds", len(history))),
        )
        self.round_recorded = bool(self.game.winner or self.game.is_draw)
        self._apply_settings_to_ui()
        self._refresh_all()
        self.save_summary_var.set(f"Loaded: {source_path.stem}")
        self._flash_message(f"Loaded {source_path.stem}")
        if self._is_ai_turn() and not self.game.winner and not self.game.is_draw:
            self._schedule_ai_turn()

    def delete_selected_save(self) -> None:
        path = self._selected_save_path()
        if path is None:
            self._flash_message("Select a save file first")
            return
        if path == self.AUTOSAVE_FILE:
            self._flash_message("Autosave cannot be deleted from the panel")
            return
        try:
            path.unlink()
        except OSError:
            self._flash_message("Could not delete save")
            return
        self._refresh_save_list()
        self._flash_message(f"Deleted {path.stem}")

    def _refresh_save_list(self) -> None:
        self.available_save_paths = sorted(self.SAVES_DIR.glob("*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
        self.save_listbox.delete(0, tk.END)
        for path in self.available_save_paths:
            label = path.stem
            if path == self.AUTOSAVE_FILE:
                label += " (autosave)"
            self.save_listbox.insert(tk.END, label)
        if self.available_save_paths:
            self.save_listbox.selection_set(0)

    def _selected_save_path(self) -> Optional[Path]:
        selection = self.save_listbox.curselection()
        if not selection:
            return None
        index = selection[0]
        if index >= len(self.available_save_paths):
            return None
        return self.available_save_paths[index]

    def _auto_resume_if_available(self) -> None:
        if self.settings.auto_save and self.AUTOSAVE_FILE.exists():
            self.load_game(self.AUTOSAVE_FILE)
        else:
            self._apply_settings_to_ui()

    def _refresh_history_list(self) -> None:
        self.history_listbox.delete(0, tk.END)
        for record in reversed(self.game.round_history):
            label = (
                f"R{record.round_number} | {record.outcome_label} | "
                f"{record.mode.replace('Human vs ', '')} | {record.timestamp[11:16]}"
            )
            self.history_listbox.insert(tk.END, label)

    def _selected_round_record(self) -> Optional[RoundRecord]:
        selection = self.history_listbox.curselection()
        if not selection:
            return self.game.round_history[-1] if self.game.round_history else None
        index = selection[0]
        reversed_history = list(reversed(self.game.round_history))
        return reversed_history[index] if index < len(reversed_history) else None

    def start_replay(self) -> None:
        record = self._selected_round_record()
        if record is None:
            self._flash_message("No completed round to replay")
            return
        self.exit_replay(restore=False)
        self.replay_mode = True
        self.replay_record = record
        self.replay_step = 0
        self.replay_var.set(f"Replaying Round {record.round_number}: {record.outcome_label}")
        self._update_labels()
        self._draw_board()
        self._run_replay()

    def _run_replay(self) -> None:
        if not self.replay_mode or self.replay_record is None:
            return
        if self.replay_step < len(self.replay_record.moves):
            self.replay_step += 1
            self._update_labels()
            self._draw_board()
            self.replay_after_id = self.root.after(600, self._run_replay)
        else:
            self.replay_var.set(
                f"Replay complete for Round {self.replay_record.round_number} | {self.replay_record.outcome_label}"
            )

    def replay_step_back(self) -> None:
        if self.replay_record is None:
            record = self._selected_round_record()
            if record is None:
                self._flash_message("No round selected")
                return
            self.replay_mode = True
            self.replay_record = record
            self.replay_step = 0
        self._cancel_replay()
        self.replay_step = max(0, self.replay_step - 1)
        self.replay_var.set(f"Replay move {self.replay_step}/{len(self.replay_record.moves)}")
        self._update_labels()
        self._draw_board()

    def replay_step_forward(self) -> None:
        if self.replay_record is None:
            record = self._selected_round_record()
            if record is None:
                self._flash_message("No round selected")
                return
            self.replay_mode = True
            self.replay_record = record
            self.replay_step = 0
        self._cancel_replay()
        self.replay_step = min(len(self.replay_record.moves), self.replay_step + 1)
        self.replay_var.set(f"Replay move {self.replay_step}/{len(self.replay_record.moves)}")
        self._update_labels()
        self._draw_board()

    def exit_replay(self, restore: bool = True) -> None:
        self._cancel_replay()
        if not self.replay_mode and self.replay_record is None:
            return
        self.replay_mode = False
        self.replay_record = None
        self.replay_step = 0
        self.replay_var.set("Replay idle")
        if restore:
            self._refresh_all()

    def _cancel_replay(self) -> None:
        if self.replay_after_id:
            self.root.after_cancel(self.replay_after_id)
            self.replay_after_id = None

    def open_settings_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Game Settings")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg=self.theme["panel"])
        dialog.resizable(False, False)

        theme_var = tk.StringVar(value=self.theme_name)
        timer_var = tk.IntVar(value=self.turn_time_limit.get())
        mode_var = tk.StringVar(value=self.game_mode.get())
        difficulty_var = tk.StringVar(value=self.ai_difficulty.get())
        auto_save_var = tk.BooleanVar(value=self.settings.auto_save)
        sound_var = tk.BooleanVar(value=self.settings.sound_enabled)
        animation_var = tk.BooleanVar(value=self.settings.highlight_animation)

        frame = ttk.Frame(dialog, padding=18, style="Card.TFrame")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(1, weight=1)

        fields = [
            ("Theme", theme_var, ["dark", "light"]),
            ("Mode", mode_var, ["Human vs Human", "Human vs AI"]),
            ("AI Difficulty", difficulty_var, ["Easy", "Medium", "Hard"]),
            ("Turn Timer", timer_var, None),
        ]

        for row, (label, variable, values) in enumerate(fields):
            ttk.Label(frame, text=label, style="Body.TLabel").grid(row=row, column=0, sticky="w", pady=6)
            if values is None:
                spin = ttk.Spinbox(frame, from_=0, to=60, textvariable=variable, width=8)
                spin.grid(row=row, column=1, sticky="ew", pady=6)
            else:
                box = ttk.Combobox(frame, textvariable=variable, values=values, state="readonly")
                box.grid(row=row, column=1, sticky="ew", pady=6)

        ttk.Checkbutton(frame, text="Enable autosave", variable=auto_save_var).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=4
        )
        ttk.Checkbutton(frame, text="Enable sound", variable=sound_var).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=4
        )
        ttk.Checkbutton(frame, text="Enable win animation", variable=animation_var).grid(
            row=6, column=0, columnspan=2, sticky="w", pady=4
        )

        button_row = ttk.Frame(frame, style="Card.TFrame")
        button_row.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        button_row.columnconfigure((0, 1), weight=1)

        def apply_and_close() -> None:
            self.theme_name = theme_var.get()
            self.game_mode.set(mode_var.get())
            self.ai_difficulty.set(difficulty_var.get())
            self.turn_time_limit.set(max(0, int(timer_var.get())))
            self.turn_seconds_left = self.turn_time_limit.get()
            self.settings = AppSettings(
                theme_name=self.theme_name,
                game_mode=self.game_mode.get(),
                ai_difficulty=self.ai_difficulty.get(),
                turn_time_limit=self.turn_time_limit.get(),
                auto_save=auto_save_var.get(),
                sound_enabled=sound_var.get(),
                highlight_animation=animation_var.get(),
            )
            self._apply_settings_to_ui()
            dialog.destroy()
            self._flash_message("Settings updated")

        ttk.Button(button_row, text="Cancel", command=dialog.destroy, style="Action.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(button_row, text="Apply", command=apply_and_close, style="Accent.TButton").grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

    def _apply_settings_to_ui(self) -> None:
        self._cancel_ai_turn()
        self._persist_ui_settings()
        self._configure_styles()
        self._restyle_listboxes()
        self._refresh_save_list()
        self._refresh_all()
        if self._is_ai_turn() and not self.game.winner and not self.game.is_draw:
            self._schedule_ai_turn()

    def _restyle_listboxes(self) -> None:
        for listbox in (self.save_listbox, self.history_listbox):
            listbox.configure(
                bg=self.theme["cell"],
                fg=self.theme["text"],
                selectbackground=self.theme["accent"],
                selectforeground=self.theme["text"],
            )

    def _play_sound(self) -> None:
        if self.settings.sound_enabled:
            self.root.bell()

    def _flash_message(self, message: str, duration_ms: int = 2600) -> None:
        self.message_var.set(message)
        if self.message_after_id:
            self.root.after_cancel(self.message_after_id)
        self.message_after_id = self.root.after(duration_ms, lambda: self.message_var.set(""))

    def _on_close(self) -> None:
        self.exit_replay()
        if self.settings.auto_save:
            self.save_game(self.AUTOSAVE_FILE, announce=False)
        self._save_settings()
        self.root.destroy()


def launch_app() -> None:
    root = tk.Tk()
    TicTacToeGUI(root)
    root.mainloop()
