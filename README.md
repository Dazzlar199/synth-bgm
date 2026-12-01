# synth-bgm

파이썬 표준 라이브러리만으로 배경 음악을 처음부터 합성합니다. 받은 음원이나 샘플을 쓰지 않고 사인파·감쇠 엔벨로프·잡음 타악기를 직접 계산하므로, 결과물에 남의 녹음이 섞이지 않아 영상 플랫폼의 저작권 자동 매칭에 걸릴 재료가 없습니다. 쇼츠·릴스·설명 영상의 잔잔한 깔림 음악용입니다.

[English summary below](#english)

## 프리셋

| 이름 | 빠르기 | 느낌 |
|---|---|---|
| `chill` | 84bpm | Cmaj7–Am7–Fmaj7–G6 전기 피아노 화음, 부드러운 킥·림·하이햇, 네 마디 건너 한 번 가락. 기본 약 100초 |
| `step` | 104bpm | Dm7–G7–Cmaj7–Am7 엇박에 짧게 끊는 화음, 걷는 베이스, 매 박 킥·손뼉·16분 하이햇, 뜯는 가락. 기본 약 97초 |

끝 1.5초는 페이드아웃, 최대 음량은 0.8(약 -2dBFS)로 맞춥니다. 같은 설정이면 언제나 같은 소리가 나옵니다(`--seed` 로 타악기 잡음만 바뀜).

## 설치

의존성이 없습니다. 파이썬 3.9 이상이면 폴더에서 바로 실행됩니다.

```bash
pip install -e .        # synth-bgm 명령을 쓰고 싶을 때
```

mp3 로 뽑으려면 `ffmpeg` 가 PATH 에 있어야 합니다(wav 는 필요 없음).

## 사용 예시

```bash
python -m synth_bgm chill -o chill.wav                 # 전체 길이(약 100초)
python -m synth_bgm step -o step.wav --seconds 30      # 30초 이상, 마디 단위로 올림
python -m synth_bgm chill -o intro.mp3 --bars 8        # mp3(ffmpeg 필요, 저역 통과 + 짧은 에코)
python examples/render_examples.py                     # examples/presets.example.toml 의 설정대로 여러 개
```

```python
from synth_bgm import render, write_wav
samples = render("step", seconds=15)      # -0.8~0.8 실수 목록
write_wav("step.wav", samples)            # 16비트 스테레오, 길이(초)를 돌려줌
```

테스트: `pip install pytest && pytest`

## 한계

- 순수 파이썬 반복문이라 느립니다. 전체 길이(약 100초) 한 곡에 10초 안팎(최신 맥 기준)이 걸립니다. 짧게 뽑거나 `--sr 22050` 으로 줄이세요.
- 프리셋 두 개뿐이고 화음·가락이 코드에 박혀 있습니다. 바꾸려면 `chill()`/`step()` 의 목록을 고칩니다.
- 모노 신호를 양쪽 채널에 똑같이 씁니다(스테레오 폭 없음). 믹싱·마스터링 도구가 아닙니다.
- 직접 합성이라 남의 음원과 겹칠 재료는 없지만, 플랫폼 자동 판정은 각 서비스의 몫이니 결과를 보장하지는 않습니다.

---

## English

**synth-bgm** synthesizes background music from scratch with only the Python standard library — sine tones, decaying envelopes and noise percussion, no samples or recordings — so there is no third-party audio for content-ID systems to match.

- Presets: `chill` (84 bpm, Cmaj7–Am7–Fmaj7–G6, ~100 s) and `step` (104 bpm, Dm7–G7–Cmaj7–Am7, ~97 s). 1.5 s fade-out, peak 0.8, deterministic.
- Install: none needed (Python 3.9+); `pip install -e .` adds the `synth-bgm` command. MP3 export needs `ffmpeg`.
- Use: `python -m synth_bgm step -o step.wav --seconds 30`, or `render("chill", bars=8)` + `write_wav(...)` from Python.
- Limits: pure-Python loops are slow (about 10 s for a full track on a recent Mac); two hard-coded presets; mono signal duplicated to both channels; no guarantee about any platform's automated claims.

License: MIT
