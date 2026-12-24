"""Unit tests for Snake Neon engine, XDG storage, and WAV audio synth."""

from __future__ import annotations

from pathlib import Path
import random
import tempfile
import unittest
import wave

from snake_neon.audio import _synthesize_wav
from snake_neon.engine import DIRS, SnakeEngine
from snake_neon.storage import UserState, load_state, save_state


class TestSnakeEngine(unittest.TestCase):
    def test_initial_state_and_start(self) -> None:
        eng = SnakeEngine(rng=random.Random(42))
        self.assertEqual(eng.state, "menu")
        self.assertEqual(len(eng.snake), 3)
        self.assertIsNotNone(eng.food)
        self.assertNotIn(eng.food, eng.snake)

        eng.start()
        self.assertEqual(eng.state, "playing")

    def test_movement_and_turn_queue_prevents_reverse(self) -> None:
        eng = SnakeEngine(rng=random.Random(1))
        eng.start()
        # Moving right: reversing left must be rejected
        self.assertFalse(eng.queue_direction("left"))
        # Rapid up -> left double turn must be accepted in queue
        self.assertTrue(eng.queue_direction("up"))
        self.assertTrue(eng.queue_direction("left"))
        self.assertEqual(len(eng.input_queue), 2)

        eng.food = (0, 0)
        eng.step()
        self.assertEqual(eng.direction, DIRS["up"])
        eng.step()
        self.assertEqual(eng.direction, DIRS["left"])

    def test_wall_collision_vs_wrap_walls(self) -> None:
        eng = SnakeEngine(wrap_walls=False, rng=random.Random(2))
        eng.start()
        eng.snake = [(eng.GRID - 1, 5), (eng.GRID - 2, 5), (eng.GRID - 3, 5)]
        eng.direction = DIRS["right"]
        eng.food = (0, 0)
        ev = eng.step()
        self.assertTrue(ev.died)
        self.assertEqual(eng.state, "over")

        # Now with wrap_walls enabled
        eng_wrap = SnakeEngine(wrap_walls=True, rng=random.Random(2))
        eng_wrap.start()
        eng_wrap.snake = [(eng_wrap.GRID - 1, 5), (eng_wrap.GRID - 2, 5), (eng_wrap.GRID - 3, 5)]
        eng_wrap.direction = DIRS["right"]
        eng_wrap.food = (0, 0)
        ev_wrap = eng_wrap.step()
        self.assertFalse(ev_wrap.died)
        self.assertEqual(eng_wrap.snake[0], (0, 5))

    def test_eating_grows_scores_levels_up_and_spawns_particles(self) -> None:
        eng = SnakeEngine(rng=random.Random(3))
        eng.start()
        for i in range(eng.FOODS_PER_LEVEL):
            hx, hy = eng.snake[0]
            eng.food = (hx + 1, hy)
            eng.direction = DIRS["right"]
            ev = eng.step()
            self.assertTrue(ev.ate)
            if i == eng.FOODS_PER_LEVEL - 1:
                self.assertTrue(ev.leveled_up)

        self.assertEqual(eng.level, 2)
        self.assertEqual(len(eng.snake), 3 + eng.FOODS_PER_LEVEL)
        self.assertEqual(eng.score, eng.FOODS_PER_LEVEL * 10)
        self.assertEqual(eng.best_score, eng.score)
        self.assertTrue(eng.is_new_record)
        self.assertGreater(len(eng.particles), 0)

    def test_moving_into_vacated_tail_is_allowed(self) -> None:
        eng = SnakeEngine(rng=random.Random(4))
        eng.start()
        # 2x2 square loop where head chases tail
        eng.snake = [(5, 5), (6, 5), (6, 6), (5, 6)]
        eng.direction = DIRS["down"]
        eng.food = (0, 0)
        ev = eng.step()
        self.assertFalse(ev.died)
        self.assertEqual(eng.snake[0], (5, 6))


class TestStorageAndAudio(unittest.TestCase):
    def test_storage_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "state.json"
            original = UserState(
                best_score=420,
                wrap_walls=True,
                sound_enabled=False,
                theme="classic",
            )
            save_state(original, path)
            loaded = load_state(path)
            self.assertEqual(loaded, original)

    def test_synthesize_wav_produces_valid_pcm(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wav_path = Path(td) / "beep.wav"
            _synthesize_wav(wav_path, 440.0, 660.0, 0.08, "triangle", 0.25)
            self.assertTrue(wav_path.exists())
            with wave.open(str(wav_path), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertGreater(wf.getnframes(), 1000)


if __name__ == "__main__":
    unittest.main()
