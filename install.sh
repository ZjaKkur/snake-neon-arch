#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${HOME}/.local"

if [[ "${1:-}" == "--uninstall" ]]; then
    make -C "$SCRIPT_DIR" PREFIX="$PREFIX" uninstall
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "${PREFIX}/share/applications" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "${PREFIX}/share/icons/hicolor" >/dev/null 2>&1 || true
    fi
    echo "Snake Neon desinstalado de ${PREFIX}."
    exit 0
fi

make -C "$SCRIPT_DIR" PREFIX="$PREFIX" install

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${PREFIX}/share/applications" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${PREFIX}/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Snake Neon instalado en ${PREFIX}."
echo "Ejecútalo con: ${PREFIX}/bin/snake-neon (o búscalo en tu lanzador de aplicaciones)."
