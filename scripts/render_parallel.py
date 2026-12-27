#!/usr/bin/env python3
"""render_parallel.py - reusable zero-deadlock multi-core chunk renderer for cinematic-docu-style.
Usage in a project script:
    from render_parallel import render_film_parallel
    render_film_parallel(plan_path, render_fn, mix_wav, out_mp4, workers=8)
Supports CPU libx264 (default, visually lossless CRF 18) or GPU HW_ENCODE=amf|nvenc."""
import os, json, time, pathlib, subprocess, multiprocessing as mp
import cv2, painter as P

def _vcodec():
    hw = os.environ.get("HW_ENCODE", "").lower()
    if hw == "amf":
        return ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "18", "-pix_fmt", "yuv420p"]
    if hw == "nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-cq", "18", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]

def _run_chunk(args):
    idx, scenes, mod_name, mod_dir, fn_name, out_mp4, log_path = args
    import sys, importlib
    if mod_dir not in sys.path: sys.path.insert(0, mod_dir)
    fn = getattr(importlib.import_module(mod_name), fn_name)
    t0 = time.time(); nf_tot = 0
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1920x1080", "-r", str(P.FPS), "-i", "-"] + _vcodec() + [str(out_mp4)]
    with open(log_path, "wb") as lf:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=lf)
        for s in scenes:
            f0, f1 = int(round(s["start"] * P.FPS)), int(round(s["end"] * P.FPS))
            nf = max(1, f1 - f0)
            for k in range(nf):
                im = fn(s["id"], k / max(1, nf - 1), (f0 + k) / P.FPS, f0 + k)
                p.stdin.write(cv2.cvtColor(P.bars(im), cv2.COLOR_BGR2RGB).tobytes())
                nf_tot += 1
        p.stdin.close(); rc = p.wait()
    if rc != 0:
        raise RuntimeError(f"chunk {idx} ffmpeg rc={rc}: {pathlib.Path(log_path).read_text('utf-8','replace')}")
    dt = time.time() - t0
    print(f"chunk {idx:02d}: {nf_tot}f in {dt:.1f}s ({nf_tot/max(dt,.1):.1f} fps)", flush=True)
    return str(out_mp4)

def render_film_parallel(plan_path, mod_name, mod_dir, fn_name, mix_wav, out_mp4, workers=None):
    plan = json.load(open(plan_path)); scenes = plan["scenes"]
    out_mp4 = pathlib.Path(out_mp4); cdir = out_mp4.parent / "_chunks"; cdir.mkdir(exist_ok=True)
    nw = min(workers or (os.cpu_count() or 4), len(scenes))
    tgt = plan["duration"] / nw; groups, cur, acc = [], [], 0.0
    for s in scenes:
        cur.append(s); acc += s["end"] - s["start"]
        if acc >= tgt and len(groups) < nw - 1: groups.append(cur); cur, acc = [], 0.0
    if cur: groups.append(cur)
    jobs = [(i, g, mod_name, str(mod_dir), fn_name, cdir / f"c_{i:02d}.mp4", cdir / f"c_{i:02d}.log") for i, g in enumerate(groups)]
    t0 = time.time()
    with mp.Pool(len(jobs)) as pool: mp4s = pool.map(_run_chunk, jobs)
    ct = cdir / "concat.txt"; ct.write_text("\n".join(f"file '{pathlib.Path(m).as_posix()}'" for m in mp4s), encoding="utf-8")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(ct),
                    "-i", str(mix_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out_mp4)], check=True)
    print(f"FINAL MP4 ({time.time()-t0:.1f}s): {out_mp4}", flush=True)
