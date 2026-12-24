# Snake Neon — Arch Linux Edition

Juego de Snake nativo para **Arch Linux** con interfaz gráfica integrada (**GTK3 + Cairo**), compatible con **Wayland** (Hyprland, Sway, GNOME, KDE) y **X11** (i3, XFCE, etc.), sin navegador ni Electron.

## Características

- **GUI nativa integrada:** ventana GTK3 oscura con renderizado vectorial Cairo a 60 FPS e interpolación suave entre casillas.
- **Dos temas incluidos:** **Neon** (glow cian/esmeralda) y **Clásico** (tablero cuadriculado verde).
- **Audio sintetizado sin archivos externos:** efectos generados en memoria y reproducidos con PipeWire (`pw-play`), con respaldo automático para PulseAudio (`paplay`) o ALSA (`aplay`).
- **Persistencia XDG:** el récord y preferencias se guardan en `~/.local/share/snake-neon/state.json`.
- **Integración completa con el escritorio:** binario `/usr/bin/snake-neon`, acceso en menú de aplicaciones (`.desktop`) e ícono SVG escalable.

## Instalación en Arch Linux (Recomendado: `makepkg`)

Desde la carpeta `snake-arch`:

```bash
makepkg -si
```

Esto verifica los tests, compila el paquete nativo `.pkg.tar.zst`, instala automáticamente las dependencias oficiales (`python`, `python-gobject`, `python-cairo`, `gtk3`, `hicolor-icon-theme`) y registra el juego en `pacman`.

### Desinstalar (si usaste `makepkg`)

```bash
sudo pacman -R snake-neon
```

## Instalación local sin `sudo` (alternativa)

Primero asegúrate de tener las dependencias en Arch:

```bash
sudo pacman -S --needed python python-gobject python-cairo gtk3
```

Luego instala en `~/.local`:

```bash
chmod +x install.sh
./install.sh
```

Para desinstalar:

```bash
./install.sh --uninstall
```

## Cómo jugar

- Desde tu lanzador de aplicaciones (rofi, wofi, GNOME, KDE): busca **Snake Neon**.
- Desde terminal:
  ```bash
  snake-neon
  ```
- Opciones de línea de comandos:
  ```bash
  snake-neon --theme classic
  snake-neon --wrap
  snake-neon --mute
  snake-neon --reset-score
  ```

### Controles

| Tecla | Acción |
| --- | --- |
| `Flechas` o `WASD` | Mover la serpiente (con cola de 3 giros rápidos) |
| `Espacio` o `P` | Iniciar / Pausar / Continuar |
| `Enter` | Iniciar / Jugar de nuevo |
| `R` | Reiniciar partida |
| `F11` | Pantalla completa |
| `Ctrl + Q` | Salir |
