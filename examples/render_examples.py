"""Render every entry of a settings file (default: presets.example.toml next to this script).

    python examples/render_examples.py [settings.toml]

Needs Python 3.11+ for tomllib (or `pip install tomli` on older versions).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

from synth_bgm import render, write_wav  # noqa: E402

cfg = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "presets.example.toml"
for job in tomllib.loads(cfg.read_text(encoding="utf-8"))["render"]:
    out = (cfg.parent / job["out"]).resolve()
    samples = render(job["preset"], bars=job.get("bars"), seconds=job.get("seconds"), seed=job.get("seed"))
    print(out, round(write_wav(out, samples), 1), "s")
