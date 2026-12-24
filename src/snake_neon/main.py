"""CLI entry point for Snake Neon."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .storage import load_state, save_state


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="snake-neon",
        description="Snake Neon — Juego de Snake nativo con GUI integrada para Arch Linux.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"snake-neon {__version__}",
    )
    parser.add_argument(
        "--theme",
        choices=("neon", "classic"),
        help="Iniciar con un tema específico (neon o classic).",
    )
    parser.add_argument(
        "--wrap",
        action="store_true",
        help="Activar modo atravesar paredes al iniciar.",
    )
    parser.add_argument(
        "--mute",
        action="store_true",
        help="Iniciar con el sonido silenciado.",
    )
    parser.add_argument(
        "--reset-score",
        action="store_true",
        help="Reiniciar el récord guardado a 0 antes de abrir el juego.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state = load_state()

    changed = False
    if args.theme is not None:
        state.theme = args.theme
        changed = True
    if args.wrap:
        state.wrap_walls = True
        changed = True
    if args.mute:
        state.sound_enabled = False
        changed = True
    if args.reset_score:
        state.best_score = 0
        changed = True

    if changed:
        save_state(state)

    try:
        from .gui import run_gui
    except (ImportError, ValueError) as exc:
        print(
            "Error: faltan dependencias gráficas de GTK3/Cairo.\n"
            "En Arch Linux instálalas con:\n"
            "  sudo pacman -S python python-gobject python-cairo gtk3\n"
            f"Detalle: {exc}",
            file=sys.stderr,
        )
        return 1

    return run_gui(state)


if __name__ == "__main__":
    raise SystemExit(main())
