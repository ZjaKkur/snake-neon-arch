"""UI-agnostic Snake game engine with smooth interpolation and particle state."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Callable, Literal

DirectionName = Literal["up", "down", "left", "right"]
GameState = Literal["menu", "playing", "paused", "over", "won"]

DIRS: dict[DirectionName, tuple[int, int]] = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    life: float
    color: tuple[float, float, float]


@dataclass
class TickEvents:
    ate: bool = False
    leveled_up: bool = False
    died: bool = False
    won: bool = False


class SnakeEngine:
    """Core logic for the Snake game, independent of any GUI toolkit."""

    GRID = 20
    BASE_TICK_MS = 135.0
    MIN_TICK_MS = 55.0
    STEP_MS_PER_LEVEL = 10.0
    FOODS_PER_LEVEL = 5

    def __init__(
        self,
        wrap_walls: bool = False,
        best_score: int = 0,
        rng: random.Random | None = None,
    ) -> None:
        self.wrap_walls = wrap_walls
        self.best_score = max(0, int(best_score))
        self._rng = rng or random.Random()

        self.snake: list[tuple[int, int]] = []
        self.prev_snake: list[tuple[int, int]] = []
        self.direction: tuple[int, int] = DIRS["right"]
        self.input_queue: list[tuple[int, int]] = []
        self.food: tuple[int, int] | None = None
        self.score: int = 0
        self.level: int = 1
        self.foods_eaten: int = 0
        self.state: GameState = "menu"
        self.accumulator_ms: float = 0.0
        self.particles: list[Particle] = []
        self.shake_ms: float = 0.0
        self.is_new_record: bool = False

        self.reset()

    @property
    def tick_ms(self) -> float:
        return max(
            self.MIN_TICK_MS,
            self.BASE_TICK_MS - (self.level - 1) * self.STEP_MS_PER_LEVEL,
        )

    @property
    def speed_multiplier(self) -> float:
        return self.BASE_TICK_MS / self.tick_ms

    @property
    def interpolation_alpha(self) -> float:
        if self.state != "playing":
            return 1.0
        return min(1.0, max(0.0, self.accumulator_ms / self.tick_ms))

    def reset(self) -> None:
        mid = self.GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.prev_snake = list(self.snake)
        self.direction = DIRS["right"]
        self.input_queue.clear()
        self.score = 0
        self.level = 1
        self.foods_eaten = 0
        self.accumulator_ms = 0.0
        self.particles.clear()
        self.shake_ms = 0.0
        self.is_new_record = False
        self._spawn_food()

    def start(self) -> None:
        self.reset()
        self.state = "playing"

    def toggle_pause(self) -> bool:
        """Toggle pause state. Returns True if state changed."""
        if self.state == "playing":
            self.state = "paused"
            return True
        if self.state == "paused":
            self.state = "playing"
            return True
        return False

    def pause_if_playing(self) -> bool:
        if self.state == "playing":
            self.state = "paused"
            return True
        return False

    def queue_direction(self, name: DirectionName) -> bool:
        if self.state != "playing":
            return False
        next_dir = DIRS[name]
        ref = self.input_queue[-1] if self.input_queue else self.direction
        # Disallow reversing directly into oneself or queuing duplicate directions
        if next_dir[0] == -ref[0] and next_dir[1] == -ref[1]:
            return False
        if next_dir == ref:
            return False
        if len(self.input_queue) >= 3:
            return False
        self.input_queue.append(next_dir)
        return True

    def _spawn_food(self) -> None:
        occupied = set(self.snake)
        free = [
            (x, y)
            for y in range(self.GRID)
            for x in range(self.GRID)
            if (x, y) not in occupied
        ]
        self.food = self._rng.choice(free) if free else None

    def _spawn_burst(
        self, gx: int, gy: int, color: tuple[float, float, float]
    ) -> None:
        cx = gx + 0.5
        cy = gy + 0.5
        count = 16
        for i in range(count):
            angle = (math.tau * i) / count + (self._rng.random() - 0.5) * 0.35
            speed = 2.4 + self._rng.random() * 4.2  # grid cells / sec
            self.particles.append(
                Particle(
                    x=cx,
                    y=cy,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    radius=0.09 + self._rng.random() * 0.11,
                    life=1.0,
                    color=color,
                )
            )

    def step(self) -> TickEvents:
        """Advance simulation by one discrete grid tick."""
        events = TickEvents()
        if self.state != "playing":
            return events

        self.prev_snake = list(self.snake)
        if self.input_queue:
            self.direction = self.input_queue.pop(0)

        head_x, head_y = self.snake[0]
        next_x = head_x + self.direction[0]
        next_y = head_y + self.direction[1]

        if self.wrap_walls:
            next_x %= self.GRID
            next_y %= self.GRID
        elif next_x < 0 or next_y < 0 or next_x >= self.GRID or next_y >= self.GRID:
            self._finish(won=False)
            events.died = True
            return events

        next_head = (next_x, next_y)
        will_eat = self.food is not None and next_head == self.food
        collision_body = self.snake if will_eat else self.snake[:-1]

        if next_head in collision_body:
            self._finish(won=False)
            events.died = True
            return events

        self.snake.insert(0, next_head)

        if will_eat:
            events.ate = True
            self.foods_eaten += 1
            self.score += self.level * 10
            if self.score > self.best_score:
                self.best_score = self.score
                self.is_new_record = True

            next_level = 1 + (self.foods_eaten // self.FOODS_PER_LEVEL)
            if next_level > self.level:
                self.level = next_level
                events.leveled_up = True

            burst_color = (0.984, 0.749, 0.141) if events.leveled_up else (0.984, 0.443, 0.522)
            if self.food is not None:
                self._spawn_burst(self.food[0], self.food[1], burst_color)

            self._spawn_food()
            if self.food is None:
                self._finish(won=True)
                events.won = True
        else:
            self.snake.pop()

        return events

    def _finish(self, won: bool) -> None:
        self.state = "won" if won else "over"
        self.shake_ms = 0.0 if won else 180.0

    def update(self, dt_ms: float) -> list[TickEvents]:
        """Advance continuous timers (particles, shake, tick accumulator)."""
        dt_ms = min(100.0, max(0.0, dt_ms))
        dt_sec = dt_ms / 1000.0

        if self.shake_ms > 0.0:
            self.shake_ms = max(0.0, self.shake_ms - dt_ms)

        # Update particles in grid-space coordinates
        alive_particles: list[Particle] = []
        drag = 0.96 ** (dt_ms / 16.67)
        for p in self.particles:
            p.x += p.vx * dt_sec
            p.y += p.vy * dt_sec
            p.vx *= drag
            p.vy *= drag
            p.life -= dt_ms / 420.0
            if p.life > 0.0:
                alive_particles.append(p)
        self.particles = alive_particles

        events: list[TickEvents] = []
        if self.state == "playing":
            self.accumulator_ms += dt_ms
            while self.accumulator_ms >= self.tick_ms and self.state == "playing":
                tick_ms = self.tick_ms
                events.append(self.step())
                self.accumulator_ms -= tick_ms
        return events
