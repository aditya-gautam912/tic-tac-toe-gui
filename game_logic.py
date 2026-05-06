from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple


BoardPosition = Tuple[int, int]


@dataclass
class MoveRecord:
    row: int
    col: int
    player: str
    move_number: int


@dataclass
class GameStats:
    x_wins: int = 0
    o_wins: int = 0
    draws: int = 0

    def as_dict(self) -> Dict[str, int]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, int]) -> "GameStats":
        return cls(
            x_wins=int(data.get("x_wins", 0)),
            o_wins=int(data.get("o_wins", 0)),
            draws=int(data.get("draws", 0)),
        )


@dataclass
class AppSettings:
    theme_name: str = "dark"
    game_mode: str = "Human vs Human"
    ai_difficulty: str = "Hard"
    turn_time_limit: int = 15
    auto_save: bool = True
    sound_enabled: bool = True
    highlight_animation: bool = True

    def as_dict(self) -> Dict[str, object]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "AppSettings":
        return cls(
            theme_name=str(data.get("theme_name", "dark")),
            game_mode=str(data.get("game_mode", "Human vs Human")),
            ai_difficulty=str(data.get("ai_difficulty", "Hard")),
            turn_time_limit=max(0, int(data.get("turn_time_limit", 15))),
            auto_save=bool(data.get("auto_save", True)),
            sound_enabled=bool(data.get("sound_enabled", True)),
            highlight_animation=bool(data.get("highlight_animation", True)),
        )


@dataclass
class RoundRecord:
    round_number: int
    mode: str
    difficulty: str
    winner: Optional[str]
    is_draw: bool
    moves: List[MoveRecord] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def outcome_label(self) -> str:
        if self.is_draw:
            return "Draw"
        return f"{self.winner} won" if self.winner else "In progress"

    def as_dict(self) -> Dict[str, object]:
        return {
            "round_number": self.round_number,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "moves": [asdict(move) for move in self.moves],
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RoundRecord":
        moves = [
            MoveRecord(
                row=int(move["row"]),
                col=int(move["col"]),
                player=str(move["player"]),
                move_number=int(move["move_number"]),
            )
            for move in data.get("moves", [])
        ]
        return cls(
            round_number=int(data.get("round_number", 0)),
            mode=str(data.get("mode", "Human vs Human")),
            difficulty=str(data.get("difficulty", "Hard")),
            winner=str(data["winner"]) if data.get("winner") is not None else None,
            is_draw=bool(data.get("is_draw", False)),
            moves=moves,
            timestamp=str(data.get("timestamp", datetime.now().isoformat(timespec="seconds"))),
        )

    def board_after_moves(self, move_count: Optional[int] = None) -> List[List[str]]:
        board = [["" for _ in range(3)] for _ in range(3)]
        applied_moves = self.moves if move_count is None else self.moves[:move_count]
        for move in applied_moves:
            board[move.row][move.col] = move.player
        return board


class TicTacToeGame:
    """Core game engine with O(1) move-time winner evaluation."""

    BOARD_SIZE = 3

    def __init__(self) -> None:
        self.stats = GameStats()
        self.round_history: List[RoundRecord] = []
        self.completed_rounds = 0
        self.reset_game()

    def reset_game(self) -> None:
        self.board: List[List[str]] = [
            ["" for _ in range(self.BOARD_SIZE)] for _ in range(self.BOARD_SIZE)
        ]
        self.current_player = "X"
        self.winner: Optional[str] = None
        self.is_draw = False
        self.moves_played = 0
        self.move_history: List[MoveRecord] = []
        self.row_counts = [0] * self.BOARD_SIZE
        self.col_counts = [0] * self.BOARD_SIZE
        self.diag_count = 0
        self.anti_diag_count = 0
        self.winning_cells: List[BoardPosition] = []

    def set_board_state(
        self,
        board: List[List[str]],
        current_player: str,
        stats: Optional[GameStats] = None,
        round_history: Optional[List[RoundRecord]] = None,
        completed_rounds: int = 0,
    ) -> None:
        self.reset_game()
        if stats is not None:
            self.stats = stats
        if round_history is not None:
            self.round_history = round_history
        self.completed_rounds = completed_rounds

        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                symbol = board[row][col]
                if symbol:
                    self._apply_symbol(row, col, symbol)
                    self.move_history.append(
                        MoveRecord(row=row, col=col, player=symbol, move_number=self.moves_played)
                    )
        self.current_player = current_player
        self._restore_terminal_state()

    def make_move(self, row: int, col: int) -> bool:
        if self.winner or self.is_draw or self.board[row][col]:
            return False

        player = self.current_player
        self._apply_symbol(row, col, player)
        self.move_history.append(
            MoveRecord(row=row, col=col, player=player, move_number=self.moves_played)
        )

        if self._has_player_won(row, col):
            self.winner = player
            self._update_stats_for_winner(player)
        elif self.moves_played == self.BOARD_SIZE * self.BOARD_SIZE:
            self.is_draw = True
            self.stats.draws += 1
        else:
            self.current_player = "O" if player == "X" else "X"
        return True

    def undo_move(self) -> Optional[MoveRecord]:
        if not self.move_history:
            return None

        if self.winner:
            self._rollback_winner_stat(self.winner)
        elif self.is_draw:
            self.stats.draws = max(0, self.stats.draws - 1)

        last_move = self.move_history.pop()
        self._remove_symbol(last_move.row, last_move.col, last_move.player)
        self.current_player = last_move.player
        self.winner = None
        self.is_draw = False
        self.winning_cells = []
        return last_move

    def available_moves(self) -> List[BoardPosition]:
        return [
            (row, col)
            for row in range(self.BOARD_SIZE)
            for col in range(self.BOARD_SIZE)
            if not self.board[row][col]
        ]

    def finish_round(self, mode: str, difficulty: str) -> Optional[RoundRecord]:
        if not (self.winner or self.is_draw):
            return None
        self.completed_rounds += 1
        record = RoundRecord(
            round_number=self.completed_rounds,
            mode=mode,
            difficulty=difficulty,
            winner=self.winner,
            is_draw=self.is_draw,
            moves=[
                MoveRecord(
                    row=move.row,
                    col=move.col,
                    player=move.player,
                    move_number=move.move_number,
                )
                for move in self.move_history
            ],
        )
        self.round_history.append(record)
        return record

    def snapshot(self) -> Dict[str, object]:
        return {
            "board": [row[:] for row in self.board],
            "current_player": self.current_player,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "moves_played": self.moves_played,
            "stats": self.stats.as_dict(),
            "move_history": [asdict(record) for record in self.move_history],
            "round_history": [record.as_dict() for record in self.round_history],
            "completed_rounds": self.completed_rounds,
        }

    def status_text(self, x_name: str = "Player X", o_name: str = "Player O") -> str:
        if self.winner == "X":
            return f"{x_name} wins the round"
        if self.winner == "O":
            return f"{o_name} wins the round"
        if self.is_draw:
            return "Round ended in a draw"
        return f"{x_name if self.current_player == 'X' else o_name} turn"

    def _restore_terminal_state(self) -> None:
        target = self.BOARD_SIZE
        for row in range(self.BOARD_SIZE):
            if abs(self.row_counts[row]) == target:
                self.winner = "X" if self.row_counts[row] > 0 else "O"
                self.winning_cells = [(row, i) for i in range(self.BOARD_SIZE)]
                return
        for col in range(self.BOARD_SIZE):
            if abs(self.col_counts[col]) == target:
                self.winner = "X" if self.col_counts[col] > 0 else "O"
                self.winning_cells = [(i, col) for i in range(self.BOARD_SIZE)]
                return
        if abs(self.diag_count) == target:
            self.winner = "X" if self.diag_count > 0 else "O"
            self.winning_cells = [(i, i) for i in range(self.BOARD_SIZE)]
            return
        if abs(self.anti_diag_count) == target:
            self.winner = "X" if self.anti_diag_count > 0 else "O"
            self.winning_cells = [(i, self.BOARD_SIZE - 1 - i) for i in range(self.BOARD_SIZE)]
            return
        if self.moves_played == self.BOARD_SIZE * self.BOARD_SIZE:
            self.is_draw = True

    def _apply_symbol(self, row: int, col: int, player: str) -> None:
        sign = 1 if player == "X" else -1
        self.board[row][col] = player
        self.moves_played += 1
        self.row_counts[row] += sign
        self.col_counts[col] += sign
        if row == col:
            self.diag_count += sign
        if row + col == self.BOARD_SIZE - 1:
            self.anti_diag_count += sign

    def _remove_symbol(self, row: int, col: int, player: str) -> None:
        sign = 1 if player == "X" else -1
        self.board[row][col] = ""
        self.moves_played = max(0, self.moves_played - 1)
        self.row_counts[row] -= sign
        self.col_counts[col] -= sign
        if row == col:
            self.diag_count -= sign
        if row + col == self.BOARD_SIZE - 1:
            self.anti_diag_count -= sign

    def _has_player_won(self, row: int, col: int) -> bool:
        target = self.BOARD_SIZE
        if abs(self.row_counts[row]) == target:
            self.winning_cells = [(row, i) for i in range(self.BOARD_SIZE)]
            return True
        if abs(self.col_counts[col]) == target:
            self.winning_cells = [(i, col) for i in range(self.BOARD_SIZE)]
            return True
        if row == col and abs(self.diag_count) == target:
            self.winning_cells = [(i, i) for i in range(self.BOARD_SIZE)]
            return True
        if row + col == self.BOARD_SIZE - 1 and abs(self.anti_diag_count) == target:
            self.winning_cells = [(i, self.BOARD_SIZE - 1 - i) for i in range(self.BOARD_SIZE)]
            return True
        return False

    def _update_stats_for_winner(self, player: str) -> None:
        if player == "X":
            self.stats.x_wins += 1
        else:
            self.stats.o_wins += 1

    def _rollback_winner_stat(self, player: str) -> None:
        if player == "X":
            self.stats.x_wins = max(0, self.stats.x_wins - 1)
        else:
            self.stats.o_wins = max(0, self.stats.o_wins - 1)
