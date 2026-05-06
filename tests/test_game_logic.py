import unittest

from game_logic import AppSettings, GameStats, RoundRecord, TicTacToeGame


class TicTacToeGameTests(unittest.TestCase):
    def test_row_counter_detects_winner_in_constant_time(self) -> None:
        game = TicTacToeGame()
        game.make_move(0, 0)
        game.make_move(1, 0)
        game.make_move(0, 1)
        game.make_move(1, 1)
        game.make_move(0, 2)

        self.assertEqual(game.winner, "X")
        self.assertEqual(game.winning_cells, [(0, 0), (0, 1), (0, 2)])
        self.assertEqual(game.stats.x_wins, 1)

    def test_draw_updates_stats_and_can_be_serialized(self) -> None:
        game = TicTacToeGame()
        moves = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0), (2, 2)]
        for row, col in moves:
            game.make_move(row, col)

        self.assertTrue(game.is_draw)
        self.assertEqual(game.stats.draws, 1)
        snapshot = game.snapshot()
        self.assertEqual(snapshot["stats"]["draws"], 1)

    def test_undo_rewinds_winner_and_stats(self) -> None:
        game = TicTacToeGame()
        game.make_move(0, 0)
        game.make_move(1, 0)
        game.make_move(0, 1)
        game.make_move(1, 1)
        game.make_move(0, 2)

        game.undo_move()

        self.assertIsNone(game.winner)
        self.assertEqual(game.current_player, "X")
        self.assertEqual(game.stats.x_wins, 0)
        self.assertEqual(game.board[0][2], "")

    def test_round_history_is_recorded_on_finish(self) -> None:
        game = TicTacToeGame()
        moves = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)]
        for row, col in moves:
            game.make_move(row, col)

        record = game.finish_round("Human vs Human", "Hard")

        self.assertIsNotNone(record)
        self.assertEqual(record.winner, "X")
        self.assertEqual(record.round_number, 1)
        self.assertEqual(len(record.moves), 5)
        self.assertEqual(game.round_history[0].outcome_label, "X won")

    def test_restoring_board_state_restores_completed_rounds_and_history(self) -> None:
        game = TicTacToeGame()
        history = [
            RoundRecord(
                round_number=1,
                mode="Human vs Human",
                difficulty="Hard",
                winner="X",
                is_draw=False,
                moves=[],
            )
        ]
        game.set_board_state(
            board=[["X", "X", "X"], ["O", "O", ""], ["", "", ""]],
            current_player="X",
            stats=GameStats(x_wins=1),
            round_history=history,
            completed_rounds=1,
        )

        self.assertEqual(game.winner, "X")
        self.assertEqual(game.completed_rounds, 1)
        self.assertEqual(len(game.round_history), 1)

    def test_round_record_can_rebuild_intermediate_board(self) -> None:
        record = RoundRecord.from_dict(
            {
                "round_number": 2,
                "mode": "Human vs AI",
                "difficulty": "Medium",
                "winner": "O",
                "is_draw": False,
                "moves": [
                    {"row": 0, "col": 0, "player": "X", "move_number": 1},
                    {"row": 1, "col": 1, "player": "O", "move_number": 2},
                ],
            }
        )

        board = record.board_after_moves(1)

        self.assertEqual(board[0][0], "X")
        self.assertEqual(board[1][1], "")

    def test_settings_serialization_round_trip(self) -> None:
        settings = AppSettings(
            theme_name="light",
            game_mode="Human vs AI",
            ai_difficulty="Medium",
            turn_time_limit=20,
            auto_save=False,
            sound_enabled=False,
            highlight_animation=False,
        )

        restored = AppSettings.from_dict(settings.as_dict())

        self.assertEqual(restored, settings)


if __name__ == "__main__":
    unittest.main()
