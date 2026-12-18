import os
import math
import wave
import struct
import random
import tempfile
import threading
import subprocess
import shutil

def _synth_and_play(segments, volume=0.26):
    """
    Synthesizes authentic retro Pokemon-style audio with frequency slides, vibrato, and LFSR noise.
    Each segment is a tuple: (f_start, f_end, duration, mode, vibrato_hz)
    mode: 'pulse25' (classic GB duty cycle), 'triangle', 'noise'
    """
    def _worker():
        try:
            sr = 22050
            frames = bytearray()
            lfsr = 0x7FFF
            noise_bit = 1

            for f0, f1, dur, mode, vib in segments:
                n_samples = max(1, int(sr * dur))
                phase = 0.0
                for i in range(n_samples):
                    prog = i / float(n_samples)
                    env = max(0.0, 1.0 - (prog ** 1.4) * 0.85)
                    freq = f0 + (f1 - f0) * prog
                    if vib > 0:
                        freq += math.sin(2.0 * math.pi * vib * (i / float(sr))) * (freq * 0.06)

                    if mode == "noise":
                        step_mod = max(1, int(sr / max(200.0, freq * 2.0)))
                        if i % step_mod == 0:
                            bit = ((lfsr >> 0) ^ (lfsr >> 1)) & 1
                            lfsr = (lfsr >> 1) | (bit << 14)
                            noise_bit = 1 if (lfsr & 1) else -1
                        val = noise_bit * volume * env
                    elif mode == "pulse25":
                        phase = (phase + freq / sr) % 1.0
                        val = (1.0 if phase < 0.25 else -1.0) * volume * env
                    else:
                        phase = (phase + freq / sr) % 1.0
                        val = (4.0 * abs(phase - 0.5) - 1.0) * volume * env

                    frames.extend(struct.pack("<h", int(max(-32767, min(32767, val * 32767)))))

            fd, path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            with wave.open(path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(frames)

            if os.name == "nt":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME)
            else:
                player = shutil.which("paplay") or shutil.which("aplay") or shutil.which("afplay")
                if player:
                    subprocess.run([player, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.remove(path)
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()

def play_snom_cry():
    """Authentic high-pitched warbling Pokemon cry with pitch slide & rapid vibrato."""
    _synth_and_play([
        (740, 1280, 0.08, "pulse25", 28),
        (1280, 960, 0.07, "pulse25", 35),
        (1040, 1580, 0.14, "pulse25", 32),
    ], volume=0.24)

def play_ice_attack():
    """Classic Pokemon Ice Beam / Powder Snow: shimmering crystal arpeggio + crunchy frost noise."""
    _synth_and_play([
        (1400, 2600, 0.08, "noise", 0),
        (1568, 1568, 0.04, "pulse25", 0),
        (2093, 2093, 0.04, "pulse25", 0),
        (2637, 2637, 0.05, "pulse25", 0),
        (2200, 900, 0.14, "noise", 0),
    ], volume=0.22)

def play_chomp():
    """Classic Pokemon Berry Eat / Pickup double-chirp."""
    _synth_and_play([
        (660, 990, 0.05, "pulse25", 0),
        (990, 1320, 0.07, "pulse25", 0),
    ], volume=0.22)

def play_power_berry():
    """Classic Pokemon Item-Get / Rare Candy 4-note fanfare!"""
    _synth_and_play([
        (587, 587, 0.07, "pulse25", 0),
        (587, 587, 0.07, "pulse25", 0),
        (587, 587, 0.07, "pulse25", 0),
        (784, 784, 0.22, "pulse25", 12),
    ], volume=0.25)

def play_freeze_capture():
    """Super-Effective Hit crunch + PokeBall Capture chime!"""
    _synth_and_play([
        (900, 320, 0.09, "noise", 0),
        (1046, 1046, 0.06, "pulse25", 0),
        (1318, 1318, 0.06, "pulse25", 0),
        (1568, 1568, 0.06, "pulse25", 0),
        (2093, 2093, 0.16, "pulse25", 10),
    ], volume=0.25)

def play_nap():
    """Pokemon Center Heal / Rest soothing descending melody."""
    _synth_and_play([
        (987, 987, 0.09, "triangle", 0),
        (987, 987, 0.09, "triangle", 0),
        (987, 987, 0.09, "triangle", 0),
        (784, 784, 0.12, "triangle", 0),
        (1175, 1175, 0.20, "triangle", 8),
    ], volume=0.26)

def play_angry():
    """Grumpy low-pitched Pokemon screech when Snom misses a timed berry!"""
    _synth_and_play([
        (340, 220, 0.08, "pulse25", 45),
        (290, 175, 0.14, "pulse25", 55),
    ], volume=0.25)
