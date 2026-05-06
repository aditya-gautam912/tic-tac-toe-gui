import random
import unittest

from ai_engine import TicTacToeAI


class TicTacToeAITests(unittest.TestCase):
    def setUp(self) -> None:
        self.ai = TicTacToeAI()

    def test_hard_ai_takes_immediate_winning_move(self) -> None:
        board = [
            ["O", "O", ""],
            ["X", "X", ""],
            ["", "", ""],
        ]

        move = self.ai.choose_move(board, "Hard")

        self.assertEqual(move, (0, 2))

    def test_hard_ai_blocks_forced_human_win(self) -> None:
        board = [
            ["X", "X", ""],
            ["", "O", ""],
            ["", "", ""],
        ]

        move = self.ai.choose_move(board, "Hard")

        self.assertEqual(move, (0, 2))

    def test_easy_ai_returns_available_move(self) -> None:
        random.seed(7)
        board = [
            ["X", "", ""],
            ["", "O", ""],
            ["", "", ""],
        ]

        move = self.ai.choose_move(board, "Easy")

        self.assertIn(move, {(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)})

    def test_no_moves_available_returns_none(self) -> None:
        board = [
            ["X", "O", "X"],
            ["X", "O", "O"],
            ["O", "X", "X"],
        ]

        move = self.ai.choose_move(board, "Hard")

        self.assertIsNone(move)


if __name__ == "__main__":
    unittest.main()
