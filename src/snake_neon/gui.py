"""Native GTK3 + Cairo desktop GUI for Snake Neon."""

from __future__ import annotations

import math
import random
import time
from typing import Any

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import __app_id__, __version__
from .audio import SoundBank
from .engine import DirectionName, SnakeEngine
from .storage import UserState, load_state, save_state

APP_CSS = b"""
window.snake-window {
    background-color: #070b14;
    color: #f1f5f9;
}

.topbar {
    padding: 12px 16px 8px 16px;
}

.brand-title {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #22d3ee;
}

.brand-sub {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: #34d399;
}

.stat-card {
    background-color: #0f172a;
    border: 1px solid rgba(148, 163, 184, 0.18);
    border-radius: 10px;
    padding: 5px 12px;
    min-width: 72px;
}

.stat-label {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #94a3b8;
}

.stat-value {
    font-size: 17px;
    font-weight: 800;
    color: #f8fafc;
}

.board-frame {
    background-color: #090f1d;
    border: 1px solid rgba(34, 211, 238, 0.35);
    border-radius: 14px;
    padding: 2px;
}

.controls-bar {
    background-color: #0f172a;
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 12px;
    padding: 8px 14px;
    margin: 0 16px 12px 16px;
}

.meta-label {
    font-size: 13px;
    color: #94a3b8;
}

.meta-value {
    font-size: 13px;
    font-weight: 700;
    color: #f1f5f9;
}

.ctrl-btn {
    background-image: none;
    background-color: #162033;
    color: #e2e8f0;
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 8px;
    padding: 5px 11px;
    min-width: 72px;
    font-size: 12px;
    font-weight: 700;
    box-shadow: none;
    text-shadow: none;
}

.ctrl-btn:hover {
    background-color: #1e2d47;
    border-color: rgba(34, 211, 238, 0.55);
}

.ctrl-check {
    color: #e2e8f0;
    font-size: 12.5px;
}

.ctrl-check check {
    background-image: none;
    background-color: #162033;
    border: 1px solid rgba(148, 163, 184, 0.35);
    border-radius: 4px;
    color: #042f2e;
    box-shadow: none;
}

.ctrl-check check:checked {
    background-color: #22d3ee;
    border-color: #22d3ee;
    color: #042f2e;
}

.hint-bar {
    color: #64748b;
    font-size: 11px;
    margin: 0 16px 10px 16px;
}
"""

THEMES: dict[str, dict[str, Any]] = {
    "neon": {
        "bg": (0.035, 0.059, 0.114),
        "checker": None,
        "grid_line": (0.58, 0.64, 0.72, 0.08),
        "food": (0.984, 0.443, 0.522),
        "food_highlight": (1.0, 0.894, 0.902),
        "head": (0.133, 0.827, 0.933),
        "tail": (0.063, 0.725, 0.506),
        "eye": (0.016, 0.184, 0.180),
        "accent": (0.133, 0.827, 0.933),
        "accent_2": (0.204, 0.827, 0.600),
        "btn_text": (0.016, 0.184, 0.180),
    },
    "classic": {
        "bg": (0.059, 0.090, 0.165),
        "checker": (0.090, 0.125, 0.212),
        "grid_line": None,
        "food": (0.957, 0.247, 0.369),
        "food_highlight": (1.0, 0.82, 0.85),
        "head": (0.290, 0.871, 0.502),
        "tail": (0.086, 0.502, 0.239),
        "eye": (0.020, 0.180, 0.086),
        "accent": (0.133, 0.773, 0.369),
        "accent_2": (0.290, 0.871, 0.502),
        "btn_text": (0.020, 0.180, 0.086),
    },
}

KEY_TO_DIR: dict[int, DirectionName] = {
    Gdk.KEY_Up: "up",
    Gdk.KEY_w: "up",
    Gdk.KEY_W: "up",
    Gdk.KEY_Down: "down",
    Gdk.KEY_s: "down",
    Gdk.KEY_S: "down",
    Gdk.KEY_Left: "left",
    Gdk.KEY_a: "left",
    Gdk.KEY_A: "left",
    Gdk.KEY_Right: "right",
    Gdk.KEY_d: "right",
    Gdk.KEY_D: "right",
}


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _rounded_rect(
    cr: cairo.Context, x: float, y: float, w: float, h: float, r: float
) -> None:
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3.0 * math.pi / 2.0)
    cr.close_path()


class SnakeWindow(Gtk.ApplicationWindow):
    """Main desktop window with integrated Cairo game canvas and GTK3 HUD."""

    def __init__(
        self,
        app: Gtk.Application,
        user_state: UserState,
    ) -> None:
        super().__init__(application=app, title="Snake Neon")
        self.user_state = user_state
        self.engine = SnakeEngine(
            wrap_walls=user_state.wrap_walls,
            best_score=user_state.best_score,
        )
        self.sound = SoundBank(enabled=user_state.sound_enabled)
        self._is_fullscreen = False
        self._last_time = time.monotonic()
        self._start_time = self._last_time
        self._frame_source_id: int | None = None
        self._overlay_btn_rect: tuple[float, float, float, float] | None = None
        self._shake_rng = random.Random()

        self.set_default_size(560, 680)
        self.set_size_request(420, 520)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_wmclass("snake-neon", "Snake Neon")
        try:
            self.set_icon_name("snake-neon")
        except Exception:
            pass

        self.get_style_context().add_class("snake-window")
        self._install_css()
        self._build_ui()
        self._sync_hud()

        self.connect("key-press-event", self._on_key_press)
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("destroy", self._on_destroy)

        self._frame_source_id = GLib.timeout_add(16, self._on_frame)

    def _install_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(APP_CSS)
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def _build_ui(self) -> None:
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(root)

        # --- Top HUD Bar ---
        topbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        topbar.get_style_context().add_class("topbar")

        brand_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        brand_box.set_valign(Gtk.Align.CENTER)
        title_lbl = Gtk.Label(label="SNAKE")
        title_lbl.set_xalign(0.0)
        title_lbl.get_style_context().add_class("brand-title")
        sub_lbl = Gtk.Label(label="NEON ARCH EDITION")
        sub_lbl.set_xalign(0.0)
        sub_lbl.get_style_context().add_class("brand-sub")
        brand_box.pack_start(title_lbl, False, False, 0)
        brand_box.pack_start(sub_lbl, False, False, 0)
        topbar.pack_start(brand_box, False, False, 0)

        # Action buttons (non-focusable so keyboard stays dedicated to game)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_box.set_valign(Gtk.Align.CENTER)

        self.pause_btn = Gtk.Button(label="Jugar")
        self.pause_btn.set_can_focus(False)
        self.pause_btn.get_style_context().add_class("ctrl-btn")
        self.pause_btn.connect("clicked", self._on_pause_or_start_clicked)

        self.restart_btn = Gtk.Button(label="Reiniciar")
        self.restart_btn.set_can_focus(False)
        self.restart_btn.get_style_context().add_class("ctrl-btn")
        self.restart_btn.connect("clicked", lambda _b: self._start_game())

        btn_box.pack_start(self.pause_btn, False, False, 0)
        btn_box.pack_start(self.restart_btn, False, False, 0)

        # Score cards
        stats_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.score_val_lbl = self._make_stat_card(stats_box, "PUNTOS", "0")
        self.best_val_lbl = self._make_stat_card(
            stats_box, "RÉCORD", str(self.engine.best_score)
        )

        topbar.pack_end(stats_box, False, False, 0)
        topbar.pack_end(btn_box, False, False, 6)
        root.pack_start(topbar, False, False, 0)

        # --- Square Canvas Area ---
        aspect = Gtk.AspectFrame(label=None, xalign=0.5, yalign=0.5, ratio=1.0, obey_child=False)
        aspect.set_shadow_type(Gtk.ShadowType.NONE)
        aspect.set_margin_start(16)
        aspect.set_margin_end(16)
        aspect.set_margin_bottom(4)

        board_box = Gtk.Box()
        board_box.get_style_context().add_class("board-frame")

        self.canvas = Gtk.DrawingArea()
        self.canvas.set_size_request(360, 360)
        self.canvas.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.canvas.connect("draw", self._on_draw)
        self.canvas.connect("button-press-event", self._on_canvas_click)

        board_box.pack_start(self.canvas, True, True, 0)
        aspect.add(board_box)
        root.pack_start(aspect, True, True, 0)

        # --- Bottom Controls Bar ---
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        controls.get_style_context().add_class("controls-bar")

        meta_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        lvl_prefix = Gtk.Label(label="Nivel")
        lvl_prefix.get_style_context().add_class("meta-label")
        self.level_val_lbl = Gtk.Label(label="1")
        self.level_val_lbl.get_style_context().add_class("meta-value")

        spd_prefix = Gtk.Label(label="Vel.")
        spd_prefix.get_style_context().add_class("meta-label")
        self.speed_val_lbl = Gtk.Label(label="1.0x")
        self.speed_val_lbl.get_style_context().add_class("meta-value")

        meta_box.pack_start(lvl_prefix, False, False, 0)
        meta_box.pack_start(self.level_val_lbl, False, False, 0)
        meta_box.pack_start(spd_prefix, False, False, 4)
        meta_box.pack_start(self.speed_val_lbl, False, False, 0)
        controls.pack_start(meta_box, False, False, 0)

        right_ctrls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        self.theme_btn = Gtk.Button(label=self._theme_label())
        self.theme_btn.set_can_focus(False)
        self.theme_btn.get_style_context().add_class("ctrl-btn")
        self.theme_btn.connect("clicked", self._on_toggle_theme)

        self.wrap_check = Gtk.CheckButton(label="Paredes")
        self.wrap_check.set_tooltip_text("Atravesar paredes al llegar al borde")
        self.wrap_check.set_active(self.user_state.wrap_walls)
        self.wrap_check.set_can_focus(False)
        self.wrap_check.get_style_context().add_class("ctrl-check")
        self.wrap_check.connect("toggled", self._on_wrap_toggled)

        self.sound_check = Gtk.CheckButton(label="Sonido")
        self.sound_check.set_active(self.user_state.sound_enabled)
        self.sound_check.set_can_focus(False)
        self.sound_check.get_style_context().add_class("ctrl-check")
        self.sound_check.connect("toggled", self._on_sound_toggled)

        right_ctrls.pack_start(self.theme_btn, False, False, 0)
        right_ctrls.pack_start(self.wrap_check, False, False, 0)
        right_ctrls.pack_start(self.sound_check, False, False, 0)
        controls.pack_end(right_ctrls, False, False, 0)

        root.pack_start(controls, False, False, 0)

        # --- Shortcut Hint ---
        hint = Gtk.Label(
            label="Flechas / WASD: mover   ·   Espacio / P: pausa   ·   R: reiniciar   ·   F11: pantalla completa"
        )
        hint.get_style_context().add_class("hint-bar")
        root.pack_start(hint, False, False, 0)

    def _make_stat_card(
        self, container: Gtk.Box, label_text: str, value_text: str
    ) -> Gtk.Label:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        card.get_style_context().add_class("stat-card")
        lbl = Gtk.Label(label=label_text)
        lbl.set_xalign(1.0)
        lbl.get_style_context().add_class("stat-label")
        val = Gtk.Label(label=value_text)
        val.set_xalign(1.0)
        val.get_style_context().add_class("stat-value")
        card.pack_start(lbl, False, False, 0)
        card.pack_start(val, False, False, 0)
        container.pack_start(card, False, False, 0)
        return val

    def _theme_label(self) -> str:
        return "Tema: Neon" if self.user_state.theme == "neon" else "Tema: Clásico"

    def _persist(self) -> None:
        self.user_state.best_score = self.engine.best_score
        self.user_state.wrap_walls = self.engine.wrap_walls
        self.user_state.sound_enabled = self.sound.enabled
        save_state(self.user_state)

    def _sync_hud(self) -> None:
        self.score_val_lbl.set_text(str(self.engine.score))
        self.best_val_lbl.set_text(str(self.engine.best_score))
        self.level_val_lbl.set_text(str(self.engine.level))
        self.speed_val_lbl.set_text(f"{self.engine.speed_multiplier:.1f}x")

        if self.engine.state == "playing":
            self.pause_btn.set_label("Pausar")
        elif self.engine.state == "paused":
            self.pause_btn.set_label("Seguir")
        else:
            self.pause_btn.set_label("Jugar")

    def _start_game(self) -> None:
        self.engine.start()
        self._last_time = time.monotonic()
        self.sound.play("start")
        self._sync_hud()
        self.canvas.queue_draw()

    def _toggle_pause(self) -> None:
        if self.engine.toggle_pause():
            self._last_time = time.monotonic()
            self._sync_hud()
            self.canvas.queue_draw()

    # --- UI Signal Handlers ---

    def _on_pause_or_start_clicked(self, _btn: Gtk.Button) -> None:
        if self.engine.state in ("playing", "paused"):
            self._toggle_pause()
        else:
            self._start_game()

    def _on_toggle_theme(self, _btn: Gtk.Button) -> None:
        self.user_state.theme = (
            "classic" if self.user_state.theme == "neon" else "neon"
        )
        self.theme_btn.set_label(self._theme_label())
        self._persist()
        self.canvas.queue_draw()

    def _on_wrap_toggled(self, check: Gtk.CheckButton) -> None:
        self.engine.wrap_walls = check.get_active()
        self._persist()

    def _on_sound_toggled(self, check: Gtk.CheckButton) -> None:
        self.sound.enabled = check.get_active()
        self._persist()

    def _on_focus_out(self, _widget: Gtk.Widget, _event: Gdk.EventFocus) -> bool:
        if self.engine.pause_if_playing():
            self._sync_hud()
            self.canvas.queue_draw()
        return False

    def _on_canvas_click(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button != 1:
            return False
        if self.engine.state != "playing" and self._overlay_btn_rect is not None:
            bx, by, bw, bh = self._overlay_btn_rect
            if bx <= event.x <= bx + bw and by <= event.y <= by + bh:
                if self.engine.state == "paused":
                    self._toggle_pause()
                else:
                    self._start_game()
                return True
        return False

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        keyval = event.keyval
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if ctrl and keyval in (Gdk.KEY_q, Gdk.KEY_Q):
            self.close()
            return True

        if keyval == Gdk.KEY_F11:
            if self._is_fullscreen:
                self.unfullscreen()
            else:
                self.fullscreen()
            self._is_fullscreen = not self._is_fullscreen
            return True

        if keyval in (Gdk.KEY_space, Gdk.KEY_p, Gdk.KEY_P):
            if self.engine.state in ("playing", "paused"):
                self._toggle_pause()
            else:
                self._start_game()
            return True

        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if self.engine.state == "paused":
                self._toggle_pause()
            elif self.engine.state != "playing":
                self._start_game()
            return True

        if keyval in (Gdk.KEY_r, Gdk.KEY_R):
            self._start_game()
            return True

        if keyval == Gdk.KEY_Escape and self.engine.state == "playing":
            self._toggle_pause()
            return True

        direction = KEY_TO_DIR.get(keyval)
        if direction is not None:
            if self.engine.state == "menu":
                self._start_game()
            self.engine.queue_direction(direction)
            return True

        return False

    def _on_frame(self) -> bool:
        now = time.monotonic()
        dt_ms = (now - self._last_time) * 1000.0
        self._last_time = now

        events = self.engine.update(dt_ms)
        hud_dirty = False
        for ev in events:
            if ev.ate:
                hud_dirty = True
                if ev.won:
                    self.sound.play("win")
                elif ev.leveled_up:
                    self.sound.play("level_up")
                else:
                    self.sound.play("eat")
                if self.engine.is_new_record:
                    self._persist()
            if ev.died:
                hud_dirty = True
                self.sound.play("game_over")
                self._persist()

        if hud_dirty:
            self._sync_hud()

        self.canvas.queue_draw()
        return True

    def _on_destroy(self, _widget: Gtk.Widget) -> None:
        if self._frame_source_id is not None:
            GLib.source_remove(self._frame_source_id)
            self._frame_source_id = None
        self._persist()
        self.sound.cleanup()

    # --- Cairo Rendering ---

    def _on_draw(self, widget: Gtk.DrawingArea, cr: cairo.Context) -> bool:
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        size = float(min(width, height))
        offset_x = (width - size) / 2.0
        offset_y = (height - size) / 2.0
        cell = size / self.engine.GRID

        theme = THEMES.get(self.user_state.theme, THEMES["neon"])
        elapsed = time.monotonic() - self._start_time

        # Fill entire drawing area with theme bg
        cr.set_source_rgb(*theme["bg"])
        cr.paint()

        cr.save()
        cr.translate(offset_x, offset_y)

        # Screen shake on collision
        if self.engine.shake_ms > 0.0:
            mag = (self.engine.shake_ms / 180.0) * (size * 0.012)
            cr.translate(
                (self._shake_rng.random() - 0.5) * 2.0 * mag,
                (self._shake_rng.random() - 0.5) * 2.0 * mag,
            )

        # Grid background
        if theme["checker"] is not None:
            cr.set_source_rgb(*theme["checker"])
            for y in range(self.engine.GRID):
                for x in range(y % 2, self.engine.GRID, 2):
                    cr.rectangle(x * cell, y * cell, cell, cell)
            cr.fill()
        elif theme["grid_line"] is not None:
            cr.set_source_rgba(*theme["grid_line"])
            cr.set_line_width(1.0)
            for i in range(1, self.engine.GRID):
                pos = round(i * cell) + 0.5
                cr.move_to(pos, 0.0)
                cr.line_to(pos, size)
                cr.move_to(0.0, pos)
                cr.line_to(size, pos)
            cr.stroke()

        # Food with radial neon glow + pulsing + specular highlight
        if self.engine.food is not None:
            fx = (self.engine.food[0] + 0.5) * cell
            fy = (self.engine.food[1] + 0.5) * cell
            pulse = 1.0 + math.sin(elapsed * 6.2) * 0.1
            r = cell * 0.34 * pulse
            fr, fg, fb = theme["food"]

            # Outer glow
            glow = cairo.RadialGradient(fx, fy, r * 0.2, fx, fy, r * 2.4)
            glow.add_color_stop_rgba(0.0, fr, fg, fb, 0.55)
            glow.add_color_stop_rgba(1.0, fr, fg, fb, 0.0)
            cr.set_source(glow)
            cr.arc(fx, fy, r * 2.4, 0.0, math.tau)
            cr.fill()

            # Core orb
            cr.set_source_rgb(fr, fg, fb)
            cr.arc(fx, fy, r, 0.0, math.tau)
            cr.fill()

            # Specular highlight
            cr.set_source_rgb(*theme["food_highlight"])
            cr.arc(fx - r * 0.28, fy - r * 0.28, r * 0.28, 0.0, math.tau)
            cr.fill()

        # Snake segments (tail -> head, interpolated smoothly between ticks)
        alpha = self.engine.interpolation_alpha
        snake = self.engine.snake
        prev_snake = self.engine.prev_snake
        head_rgb = theme["head"]
        tail_rgb = theme["tail"]
        seg_count = max(1, len(snake) - 1)

        for i in range(len(snake) - 1, -1, -1):
            curr = snake[i]
            prev = prev_snake[min(i, len(prev_snake) - 1)] if prev_snake else curr
            wrapped = abs(curr[0] - prev[0]) > 1 or abs(curr[1] - prev[1]) > 1
            gx = float(curr[0]) if wrapped else _lerp(prev[0], curr[0], alpha)
            gy = float(curr[1]) if wrapped else _lerp(prev[1], curr[1], alpha)

            ratio = i / seg_count
            pad = cell * (0.06 if i == 0 else (0.10 + ratio * 0.07))
            seg_size = cell - pad * 2.0
            sr = _lerp(head_rgb[0], tail_rgb[0], ratio)
            sg = _lerp(head_rgb[1], tail_rgb[1], ratio)
            sb = _lerp(head_rgb[2], tail_rgb[2], ratio)

            sx = gx * cell + pad
            sy = gy * cell + pad

            if i == 0:
                # Head glow aura
                hcx = (gx + 0.5) * cell
                hcy = (gy + 0.5) * cell
                hglow = cairo.RadialGradient(hcx, hcy, cell * 0.15, hcx, hcy, cell * 1.15)
                hglow.add_color_stop_rgba(0.0, head_rgb[0], head_rgb[1], head_rgb[2], 0.42)
                hglow.add_color_stop_rgba(1.0, head_rgb[0], head_rgb[1], head_rgb[2], 0.0)
                cr.set_source(hglow)
                cr.arc(hcx, hcy, cell * 1.15, 0.0, math.tau)
                cr.fill()

                cr.set_source_rgb(sr, sg, sb)
                _rounded_rect(cr, sx, sy, seg_size, seg_size, cell * 0.28)
                cr.fill()

                # Directional eyes
                dx, dy = self.engine.direction
                eye_fwd = cell * 0.16
                eye_spread = cell * 0.19
                eye_r = max(2.0, cell * 0.105)
                ex1 = hcx + dx * eye_fwd - dy * eye_spread
                ey1 = hcy + dy * eye_fwd + dx * eye_spread
                ex2 = hcx + dx * eye_fwd + dy * eye_spread
                ey2 = hcy + dy * eye_fwd - dx * eye_spread

                cr.set_source_rgb(*theme["eye"])
                cr.arc(ex1, ey1, eye_r, 0.0, math.tau)
                cr.arc(ex2, ey2, eye_r, 0.0, math.tau)
                cr.fill()
            else:
                cr.set_source_rgb(sr, sg, sb)
                _rounded_rect(cr, sx, sy, seg_size, seg_size, cell * 0.24)
                cr.fill()

        # Particles
        for p in self.engine.particles:
            px = p.x * cell
            py = p.y * cell
            pr = max(1.0, p.radius * cell * p.life)
            cr.set_source_rgba(p.color[0], p.color[1], p.color[2], max(0.0, p.life))
            cr.arc(px, py, pr, 0.0, math.tau)
            cr.fill()

        # State Overlay (menu / paused / game over / won)
        if self.engine.state != "playing":
            self._draw_overlay(cr, size, offset_x, offset_y, theme)
        else:
            self._overlay_btn_rect = None

        cr.restore()
        return False

    def _draw_overlay(
        self,
        cr: cairo.Context,
        size: float,
        offset_x: float,
        offset_y: float,
        theme: dict[str, Any],
    ) -> None:
        cr.set_source_rgba(0.027, 0.043, 0.078, 0.78)
        cr.rectangle(0.0, 0.0, size, size)
        cr.fill()

        badge = ""
        if self.engine.state == "menu":
            title = "SNAKE NEON"
            subtitle = "Come, crece y evita chocar contigo mismo"
            btn_text = "Iniciar Juego"
        elif self.engine.state == "paused":
            title = "PAUSA"
            subtitle = "Pulsa Espacio o haz clic para continuar"
            btn_text = "Continuar"
        elif self.engine.state == "won":
            badge = "VICTORIA"
            title = "¡TABLERO COMPLETO!"
            subtitle = f"Partida perfecta · {self.engine.score} puntos"
            btn_text = "Jugar de nuevo"
        else:
            if self.engine.is_new_record and self.engine.score > 0:
                badge = "NUEVO RÉCORD"
            title = "GAME OVER"
            subtitle = f"Puntos: {self.engine.score}  ·  Nivel: {self.engine.level}"
            btn_text = "Jugar de nuevo"

        cx = size / 2.0
        cy = size / 2.0

        # Optional badge pill
        if badge:
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(size * 0.026)
            ext = cr.text_extents(badge)
            pw = ext.width + 26.0
            ph = 24.0
            px = cx - pw / 2.0
            py = cy - size * 0.175
            cr.set_source_rgba(0.984, 0.749, 0.141, 0.16)
            _rounded_rect(cr, px, py, pw, ph, ph / 2.0)
            cr.fill_preserve()
            cr.set_source_rgba(0.984, 0.749, 0.141, 0.55)
            cr.set_line_width(1.2)
            cr.stroke()
            cr.set_source_rgb(0.984, 0.749, 0.141)
            cr.move_to(cx - ext.width / 2.0 - ext.x_bearing, py + ph / 2.0 + ext.height / 2.0)
            cr.show_text(badge)

        # Title
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(size * 0.072)
        ext = cr.text_extents(title)
        cr.set_source_rgb(0.95, 0.97, 0.99)
        cr.move_to(cx - ext.width / 2.0 - ext.x_bearing, cy - size * 0.04)
        cr.show_text(title)

        # Subtitle
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size * 0.032)
        ext = cr.text_extents(subtitle)
        cr.set_source_rgb(0.58, 0.64, 0.72)
        cr.move_to(cx - ext.width / 2.0 - ext.x_bearing, cy + size * 0.025)
        cr.show_text(subtitle)

        # Primary button
        bw = size * 0.42
        bh = size * 0.095
        bx = cx - bw / 2.0
        by = cy + size * 0.085

        grad = cairo.LinearGradient(bx, by, bx + bw, by + bh)
        grad.add_color_stop_rgb(0.0, *theme["accent"])
        grad.add_color_stop_rgb(1.0, *theme["accent_2"])
        cr.set_source(grad)
        _rounded_rect(cr, bx, by, bw, bh, bh / 2.0)
        cr.fill()

        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(size * 0.035)
        ext = cr.text_extents(btn_text)
        cr.set_source_rgb(*theme["btn_text"])
        cr.move_to(
            cx - ext.width / 2.0 - ext.x_bearing,
            by + bh / 2.0 + ext.height / 2.0 - 1.0,
        )
        cr.show_text(btn_text)

        # Save clickable hitbox in widget coordinates
        self._overlay_btn_rect = (offset_x + bx, offset_y + by, bw, bh)


class SnakeApplication(Gtk.Application):
    """GTK Application wrapper for single-instance desktop integration."""

    def __init__(self, initial_state: UserState) -> None:
        super().__init__(application_id=__app_id__)
        self.initial_state = initial_state
        self.window: SnakeWindow | None = None

    def do_activate(self) -> None:
        if self.window is None:
            self.window = SnakeWindow(self, self.initial_state)
            self.window.show_all()
        self.window.present()


def run_gui(initial_state: UserState | None = None) -> int:
    state = initial_state if initial_state is not None else load_state()
    app = SnakeApplication(state)
    return int(app.run(None))
