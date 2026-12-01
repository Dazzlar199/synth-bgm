"""Command line: python -m synth_bgm [chill|step] [-o out.wav|out.mp3] [--seconds N | --bars N] [--seed N]"""
import argparse
import tempfile
from pathlib import Path

from . import PRESETS, SR, render, to_mp3, write_wav


def main(argv=None):
    ap = argparse.ArgumentParser(prog="synth-bgm", description="Synthesize royalty-free background music (stdlib only).")
    ap.add_argument("preset", nargs="?", default="chill", choices=sorted(PRESETS))
    ap.add_argument("-o", "--out", help="output .wav or .mp3 (mp3 needs ffmpeg). Default: <preset>.wav")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--seconds", type=float, help="minimum length, rounded up to whole bars")
    g.add_argument("--bars", type=int, help="length in bars (default: full loop, about 100 s)")
    ap.add_argument("--seed", type=int, help="random seed for the noise percussion")
    ap.add_argument("--sr", type=int, default=SR, help="sample rate (default 44100)")
    a = ap.parse_args(argv)
    out = Path(a.out or f"{a.preset}.wav")
    samples = render(a.preset, bars=a.bars, seconds=a.seconds, seed=a.seed, sr=a.sr)
    if out.suffix.lower() == ".mp3":
        with tempfile.TemporaryDirectory() as d:
            wav = Path(d) / "tmp.wav"
            dur = write_wav(wav, samples, a.sr)
            to_mp3(wav, out, a.preset)
    else:
        dur = write_wav(out, samples, a.sr)
    print(out, round(dur, 1), "s")


if __name__ == "__main__":
    main()
