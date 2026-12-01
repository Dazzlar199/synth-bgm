import shutil
import wave

import pytest

from synth_bgm import SR, bars_for_seconds, render, to_mp3, write_wav
from synth_bgm.__main__ import main


@pytest.mark.parametrize("preset,bpm", [("chill", 84), ("step", 104)])
def test_length_and_level(preset, bpm, tmp_path):
    s = render(preset, bars=2, sr=8000)
    assert len(s) == int(2 * 4 * 60 / bpm * 8000)
    assert max(abs(v) for v in s) == pytest.approx(0.8)
    assert abs(s[-1]) < 1e-9  # faded out


def test_seconds_round_up_to_bars():
    assert bars_for_seconds(5, "chill") == 2       # one 84 bpm bar is ~2.86 s
    assert bars_for_seconds(0.1, "step") == 1


def test_deterministic():
    assert render("step", bars=1, sr=4000) == render("step", bars=1, sr=4000)
    assert render("step", bars=3, sr=4000) != render("step", bars=3, sr=4000, seed=1)


def test_wav_file(tmp_path, capsys):
    out = tmp_path / "chill.wav"
    main(["chill", "-o", str(out), "--seconds", "5"])
    with wave.open(str(out)) as w:
        assert w.getnchannels() == 2 and w.getsampwidth() == 2 and w.getframerate() == SR
        dur = w.getnframes() / w.getframerate()
    assert 5 <= dur < 5 + 4 * 60 / 84
    assert "chill.wav" in capsys.readouterr().out


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_mp3(tmp_path):
    wav = tmp_path / "a.wav"
    write_wav(wav, render("step", bars=1, sr=22050), 22050)
    mp3 = to_mp3(wav, tmp_path / "a.mp3", "step")
    assert mp3.stat().st_size > 1000
