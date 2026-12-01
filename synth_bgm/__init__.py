"""Synthesize royalty-free background music from scratch, using only the Python standard library.

Every sample is computed here (sine tones, decaying envelopes, noise percussion), so there is no
third-party recording in the output that a content-ID system could match.

    from synth_bgm import render, write_wav
    samples = render("chill", bars=8)          # list of floats in [-0.8, 0.8]
    write_wav("chill.wav", samples)

Presets:
    chill  84 bpm, Cmaj7-Am7-Fmaj7-G6 electric-piano chords, soft kick/rim/hat, sparse melody
    step   104 bpm, Dm7-G7-Cmaj7-Am7 staccato off-beat chords, walking bass, plucked lead
"""
import math
import random
import shutil
import struct
import subprocess
import wave
from pathlib import Path

__version__ = "0.1.0"
SR = 44100

# Optional ffmpeg post-processing used when exporting mp3 (gentle low-pass + short echo).
MP3_FILTERS = {
    "chill": "lowpass=f=9000,aecho=0.8:0.6:60:0.25",
    "step": "lowpass=f=10000,aecho=0.8:0.5:40:0.2",
}


def _add(buf, at, dur, fn, sr=SR):
    start = int(at * sr)
    for k in range(int(dur * sr)):
        if start + k < len(buf):
            buf[start + k] += fn(k / sr)


def _finish(buf, sr=SR, fade_s=1.5, peak_level=0.8):
    n = len(buf)
    fade = min(int(fade_s * sr), n)
    for k in range(fade):
        buf[n - 1 - k] *= k / fade
    peak = max((abs(v) for v in buf), default=0) or 1
    return [v / peak * peak_level for v in buf]


def chill(bars=36, bpm=84, seed=7, sr=SR):
    """Calm loop: electric-piano chords on beats 1 and 3, bass, kick/rim/hat from bar 3, melody every other 4 bars."""
    random.seed(seed)
    beat_s = 60 / bpm
    chords = [(261.63, 329.63, 392.00, 493.88), (220.00, 261.63, 329.63, 392.00),
              (174.61, 220.00, 261.63, 329.63), (196.00, 246.94, 293.66, 329.63)]   # Cmaj7 Am7 Fmaj7 G6
    bass = [65.41, 55.00, 43.65, 49.00]
    melody = [(0, 659.25), (1.5, 587.33), (2.5, 523.25), (4, 493.88), (5.5, 523.25), (7, 392.00),
              (8, 440.00), (9.5, 523.25), (10.5, 440.00), (12, 392.00), (13, 493.88), (14.5, 587.33)]
    buf = [0.0] * int(bars * 4 * beat_s * sr)
    for bar in range(bars):
        t0, chord = bar * 4 * beat_s, chords[bar % 4]
        for j, f in enumerate(chord):      # chord notes slightly staggered, like a strummed electric piano
            for hit in (0, 2):
                _add(buf, t0 + hit * beat_s + j * 0.012, 2 * beat_s,
                     lambda t, f=f: 0.055 * math.exp(-t * 2.2) * (math.sin(2 * math.pi * f * t) + 0.35 * math.sin(4 * math.pi * f * t)), sr)
        b = bass[bar % 4]
        for hit in (0, 1.5, 2.5):
            _add(buf, t0 + hit * beat_s, 0.9 * beat_s, lambda t, b=b: 0.16 * math.exp(-t * 3.0) * math.sin(2 * math.pi * b * t), sr)
        if bar >= 2:
            for beat in range(4):          # kick on 1 and 3, rim on 2 and 4, eighth-note hat
                if beat % 2 == 0:
                    _add(buf, t0 + beat * beat_s, 0.18,
                         lambda t: 0.30 * math.exp(-t * 22) * math.sin(2 * math.pi * (110 * math.exp(-t * 30) + 45) * t), sr)
                else:
                    _add(buf, t0 + beat * beat_s, 0.07, lambda t: 0.07 * math.exp(-t * 60) * (random.random() * 2 - 1), sr)
                for half in (0, 0.5):
                    _add(buf, t0 + (beat + half) * beat_s, 0.03, lambda t: 0.022 * math.exp(-t * 120) * (random.random() * 2 - 1), sr)
        if bar >= 4 and (bar // 4) % 2 == 1:   # melody on every other group of 4 bars
            for at, f in melody:
                if bar % 4 == int(at // 4):
                    _add(buf, t0 + (at % 4) * beat_s, 1.2 * beat_s,
                         lambda t, f=f: 0.05 * math.exp(-t * 3.2) * math.sin(2 * math.pi * f * t) * (1 + 0.004 * math.sin(2 * math.pi * 5 * t)), sr)
    return _finish(buf, sr)


def step(bars=42, bpm=104, seed=11, sr=SR):
    """Brisk loop: staccato off-beat chords, walking bass, four-on-the-floor kick, claps, 16th hats, plucked lead."""
    random.seed(seed)
    beat_s = 60 / bpm
    chords = [(293.66, 349.23, 440.00, 523.25), (196.00, 246.94, 293.66, 349.23),
              (261.63, 329.63, 392.00, 493.88), (220.00, 261.63, 329.63, 392.00)]   # Dm7 G7 Cmaj7 Am7
    bass = [73.42, 49.00, 65.41, 55.00]
    lead = [(0, 587.33), (0.75, 698.46), (1.5, 880.00), (2.5, 783.99), (4, 783.99), (4.75, 698.46), (5.5, 587.33), (6.5, 493.88),
            (8, 523.25), (8.75, 659.25), (9.5, 783.99), (10.5, 659.25), (12, 659.25), (12.75, 523.25), (13.5, 440.00), (14.5, 523.25)]
    buf = [0.0] * int(bars * 4 * beat_s * sr)
    for bar in range(bars):
        t0, chord = bar * 4 * beat_s, chords[bar % 4]
        for hit in (0.5, 1.5, 2.5, 3.5):      # short chords on the off-beats
            for j, f in enumerate(chord):
                _add(buf, t0 + hit * beat_s + j * 0.006, 0.28,
                     lambda t, f=f: 0.04 * math.exp(-t * 9) * (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(6 * math.pi * f * t)), sr)
        b = bass[bar % 4]
        for hit in (0, 1, 2, 2.5, 3):         # walking bass
            _add(buf, t0 + hit * beat_s, 0.8 * beat_s,
                 lambda t, b=b: 0.17 * math.exp(-t * 4.5) * (math.sin(2 * math.pi * b * t) + 0.25 * math.sin(4 * math.pi * b * t)), sr)
        if bar >= 2:
            for k in range(4):                # kick every beat, clap-like noise on 2 and 4, 16th hats
                _add(buf, t0 + k * beat_s, 0.16,
                     lambda t: 0.26 * math.exp(-t * 26) * math.sin(2 * math.pi * (120 * math.exp(-t * 34) + 48) * t), sr)
                if k % 2 == 1:
                    _add(buf, t0 + k * beat_s, 0.09, lambda t: 0.085 * math.exp(-t * 48) * (random.random() * 2 - 1), sr)
                for q in (0, 0.25, 0.5, 0.75):
                    _add(buf, t0 + (k + q) * beat_s, 0.025,
                         lambda t, q=q: (0.02 if q in (0, 0.5) else 0.011) * math.exp(-t * 150) * (random.random() * 2 - 1), sr)
        if bar >= 4 and (bar // 4) % 2 == 1:  # plucked lead on every other group of 4 bars
            for at, f in lead:
                if bar % 4 == int(at // 4):
                    _add(buf, t0 + (at % 4) * beat_s, 0.5 * beat_s,
                         lambda t, f=f: 0.045 * math.exp(-t * 7) * (math.sin(2 * math.pi * f * t) + 0.5 * math.sin(4 * math.pi * f * t)), sr)
    return _finish(buf, sr)


PRESETS = {"chill": (chill, 84), "step": (step, 104)}


def bars_for_seconds(seconds, preset):
    """Smallest whole number of bars that lasts at least ``seconds``."""
    bpm = PRESETS[preset][1]
    return max(1, math.ceil(seconds / (4 * 60 / bpm)))


def render(preset="chill", bars=None, seconds=None, seed=None, sr=SR):
    """Render a preset. Give ``bars`` or ``seconds`` (rounded up to whole bars); default is the full ~100 s loop."""
    fn, _ = PRESETS[preset]
    kw = {"sr": sr}
    if seconds is not None:
        bars = bars_for_seconds(seconds, preset)
    if bars is not None:
        kw["bars"] = bars
    if seed is not None:
        kw["seed"] = seed
    return fn(**kw)


def write_wav(path, samples, sr=SR):
    """16-bit stereo WAV (same signal on both channels). Returns the duration in seconds."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<hh", s, s) for s in (int(v * 32767) for v in samples)))
    return len(samples) / sr


def to_mp3(wav_path, mp3_path, preset="chill", bitrate="192k"):
    """Encode with ffmpeg (must be on PATH), applying the preset's low-pass + echo."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-af", MP3_FILTERS[preset],
                    "-b:a", bitrate, str(mp3_path)], check=True)
    return Path(mp3_path)
