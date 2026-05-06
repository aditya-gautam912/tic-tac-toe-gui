from __future__ import annotations

import random
from typing import List, Optional, Tuple


Board = List[List[str]]
Move = Tuple[int, int]


class TicTacToeAI:
    """Minimax-driven AI with selectable difficulty levels."""

    def __init__(self, ai_symbol: str = "O", human_symbol: str = "X") -> None:
        self.ai_symbol = ai_symbol
        self.human_symbol = human_symbol

    def choose_move(self, board: Board, difficulty: str) -> Optional[Move]:
        moves = self._available_moves(board)
        if not moves:
            return None

        difficulty = difficulty.lower()
        if difficulty == "easy":
            return random.choice(moves)
        if difficulty == "medium":
            if random.random() < 0.4:
                return random.choice(moves)
            return self._best_move(board)
        return self._best_move(board)

    def _best_move(self, board: Board) -> Move:
        best_score = float("-inf")
        best_move = self._available_moves(board)[0]

        for row, col in self._available_moves(board):
            board[row][col] = self.ai_symbol
            score = self._minimax(board, depth=0, maximizing=False)
            board[row][col] = ""
            if score > best_score:
                best_score = score
                best_move = (row, col)
        return best_move

    def _minimax(self, board: Board, depth: int, maximizing: bool) -> int:
        winner = self._winner(board)
        if winner == self.ai_symbol:
            return 10 - depth
        if winner == self.human_symbol:
            return depth - 10
        if not self._available_moves(board):
            return 0

        if maximizing:
            best_score = float("-inf")
            for row, col in self._available_moves(board):
                board[row][col] = self.ai_symbol
                score = self._minimax(board, depth + 1, False)
                board[row][col] = ""
                best_score = max(best_score, score)
            return int(best_score)

        best_score = float("inf")
        for row, col in self._available_moves(board):
            board[row][col] = self.human_symbol
            score = self._minimax(board, depth + 1, True)
            board[row][col] = ""
            best_score = min(best_score, score)
        return int(best_score)

    def _winner(self, board: Board) -> Optional[str]:
        lines = []
        lines.extend(board)
        lines.extend([[board[r][c] for r in range(3)] for c in range(3)])
        lines.append([board[i][i] for i in range(3)])
        lines.append([board[i][2 - i] for i in range(3)])

        for line in lines:
            if line[0] and line.count(line[0]) == 3:
                return line[0]
        return None

    def _available_moves(self, board: Board) -> List[Move]:
        return [(r, c) for r in range(3) for c in range(3) if not board[r][c]]
