"""Zero-dependency procedural audio synthesizer using PipeWire/PulseAudio/ALSA."""

from __future__ import annotations

import atexit
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import wave


def _detect_player() -> list[str] | None:
    """Find an available Linux audio CLI player (PipeWire first for Arch Linux)."""
    if shutil.which("pw-play"):
        return ["pw-play"]
    if shutil.which("paplay"):
        return ["paplay"]
    if shutil.which("aplay"):
        return ["aplay", "-q"]
    return None


def _synthesize_wav(
    filepath: Path,
    freq_start: float,
    freq_end: float,
    duration_sec: float,
    waveform: str = "sine",
    volume: float = 0.25,
    sample_rate: int = 22050,
) -> None:
    """Write a short synthesized 16-bit mono PCM WAV file."""
    num_samples = max(1, int(sample_rate * duration_sec))
    frames = bytearray()
    phase = 0.0

    for i in range(num_samples):
        t = i / num_samples
        # Smooth exponential frequency glide
        freq = freq_start * ((freq_end / freq_start) ** t)
        phase += math.tau * freq / sample_rate

        if waveform == "triangle":
            val = (2.0 / math.pi) * math.asin(math.sin(phase))
        elif waveform == "sawtooth":
            cyc = (phase / math.tau) % 1.0
            val = 2.0 * cyc - 1.0
        else:
            val = math.sin(phase)

        # Attack + exponential release envelope to avoid clicks
        attack = min(1.0, i / max(1, int(sample_rate * 0.008)))
        decay = math.exp(-4.5 * t)
        sample = int(max(-1.0, min(1.0, val * volume * attack * decay)) * 32767)
        frames.extend(struct.pack("<h", sample))

    with wave.open(str(filepath), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


class SoundBank:
    """Generates and plays lightweight retro synth sound effects asynchronously."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._player = _detect_player()
        self._tmpdir: Path | None = None
        self._clips: dict[str, Path] = {}
        self._procs: list[subprocess.Popen[bytes]] = []
        self._init_clips()
        atexit.register(self.cleanup)

    def _init_clips(self) -> None:
        if self._player is None:
            return
        try:
            runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
            base_dir = runtime_dir if runtime_dir and os.path.isdir(runtime_dir) else None
            self._tmpdir = Path(tempfile.mkdtemp(prefix="snake-neon-sfx-", dir=base_dir))
            specs = {
                "start": (330.0, 495.0, 0.09, "triangle", 0.22),
                "eat": (440.0, 660.0, 0.09, "sine", 0.25),
                "level_up": (520.0, 880.0, 0.16, "triangle", 0.28),
                "game_over": (220.0, 75.0, 0.24, "sawtooth", 0.20),
                "win": (523.0, 1046.0, 0.30, "triangle", 0.28),
            }
            for name, (f0, f1, dur, wave_type, vol) in specs.items():
                clip_path = self._tmpdir / f"{name}.wav"
                _synthesize_wav(clip_path, f0, f1, dur, wave_type, vol)
                self._clips[name] = clip_path
        except OSError:
            self._clips.clear()

    def play(self, name: str) -> None:
        if not self.enabled or self._player is None:
            return
        clip = self._clips.get(name)
        if clip is None or not clip.exists():
            return
        # Reap finished audio subprocesses
        self._procs = [p for p in self._procs if p.poll() is None]
        try:
            proc = subprocess.Popen(
                [*self._player, str(clip)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._procs.append(proc)
        except OSError:
            pass

    def cleanup(self) -> None:
        for proc in self._procs:
            try:
                if proc.poll() is None:
                    proc.terminate()
            except OSError:
                pass
        self._procs.clear()
        if self._tmpdir and self._tmpdir.exists():
            shutil.rmtree(self._tmpdir, ignore_errors=True)
            self._tmpdir = None
