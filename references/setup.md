# Setup (once per machine)

Not in this package because of size or licence. Check each licence again before publishing.

| Need | Get it |
|---|---|
| Python | `pip install numpy scipy opencv-python-headless pillow soundfile kokoro-onnx praat-parselmouth playwright sherpa-onnx`; also ffmpeg and Chrome or Chromium |
| Voice model | `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the GitHub releases of thewh1teagle/kokoro-onnx, both in MODEL_DIR |
| Orchestra | GitHub repo of VSCO 2 Community Edition (CC0). Build once with `scripts/orchestra_bank.py`; its header shows how |
| Actors | `.vrm` models whose licence allows your use; in SITE: `npm i three @pixiv/three-vrm`, then copy `assets/characters.*` there |
| Recorded motion | GitHub una-dinosauria/cmu-mocap (free for research and commercial use). `python3 scripts/bvh2vrm.py 09_01.bvh SITE/mo/09_01.json --end 6` |
| Lettering | Cinzel (OFL): npm `@fontsource/cinzel`, convert to .ttf, set `TITLE_FONT=/path/font.ttf` |
| Speech check | sherpa-onnx whisper base.en from the GitHub releases of k2-fsa/sherpa-onnx |

`painter.py` reads the actors from `CHAR_DIR`.

## Speed (Without Losing Any Detail)
- **Stills first, render once:** Always inspect 1 still per scene before running a full encode.
- **Parallel scene chunks:** Split scenes across CPU cores (`multiprocessing.Pool`), encode each chunk as an independent `.mp4`, then join losslessly with `ffmpeg -f concat -safe 0 -i concat.txt -c copy` and mux audio with `-c:v copy`.
- **Zero-loss filter optimization:** `painter.kuwa()` shares 3 box blurs across all 4 quadrants (identical pixels to 13 blurs, ~3-4× faster), and `MAP_X`/`MAP_Y`/`VIG_BASE` are precomputed once at import.
- **Encoding quality vs speed:** Use `libx264 -crf 17-18 -preset veryfast` (or `-preset slow` for final delivery) for visually lossless detail. For GPU encoding, use `h264_nvenc -preset p7 -tune hq -cq 19` (NVIDIA), `h264_amf -quality quality -rc cqp -qp_i 18 -qp_p 18` (AMD), or `h264_videotoolbox -q:v 70` (macOS).
- **Avoid Windows pipe deadlocks:** Never pass `stderr=subprocess.PIPE` to `ffmpeg` without draining it — write stderr to a log file or `subprocess.DEVNULL`.
CMU asks for this credit: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
