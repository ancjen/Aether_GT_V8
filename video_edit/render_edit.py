"""
GPU-Accelerated 4-Worker 1080p30 180° Shutter Motion-Blur Renderer & 16-Frame QA Stills Generator
for the Aether GT-V8 Bilibili Viral Supercar Edit (24.000s, 720 frames).
"""

import argparse
import asyncio
import functools
import io
import json
import shutil
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.async_api import async_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EDIT_DIR = Path(__file__).resolve().parent
AUDIO_WAV = EDIT_DIR / "audio" / "aether_gt_v8_edit_score.wav"
FRAMES_DIR = EDIT_DIR / "render_frames"
DEFAULT_OUT = PROJECT_ROOT / "aether_gt_v8_bilibili_edit_1080p30.mp4"

W, H = 1920, 1080
FPS = 30
TOTAL_FRAMES = 720  # 24.000s @ 30fps
DUR = TOTAL_FRAMES / float(FPS)
WORKERS = 4
SHUTTER_DEG = 180.0

# Exact hard-cut timestamps so 180° shutter sub-frames NEVER blend across two different camera setups!
HARD_CUTS = [
    1.50, 3.60, 6.00, 7.68, 8.40, 10.32, 12.24, 13.20, 14.16, 15.12, 16.80, 22.40,
]

_u = np.arange(256, dtype=np.float32) / 255.0
SRGB_TO_LIN = np.where(_u <= 0.04045, _u / 12.92, ((_u + 0.055) / 1.055) ** 2.4).astype(np.float32)
_l = np.arange(65536, dtype=np.float32) / 65535.0
LIN_TO_SRGB = np.clip(
    np.rint(np.where(_l <= 0.0031308, _l * 12.92, 1.055 * np.power(_l, 1.0 / 2.4) - 0.055) * 255.0),
    0, 255,
).astype(np.uint8)


def crosses_cut(t0: float, t1: float) -> bool:
    return any((t0 - 1e-4) < c < (t1 + 1e-4) for c in HARD_CUTS)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(PROJECT_ROOT))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def decode_rgb(raw: bytes) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))


async def render_stills(out_jpg: Path):
    srv, port = start_server()
    url = f"http://127.0.0.1:{port}/video_edit/comp.html"
    times = [
        0.70, 2.75, 4.75, 6.80,
        8.05, 9.10, 10.36, 11.45,
        12.65, 13.65, 14.85, 15.48,
        17.78, 19.10, 21.20, 23.20,
    ]
    sheet = Image.new("RGB", (1920, 1080), (8, 10, 15))
    draw = ImageDraw.Draw(sheet)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge",
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=d3d11",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--disable-gpu-sandbox",
            ],
        )
        page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)

        await page.goto(url, wait_until="load", timeout=45000)
        await page.evaluate("() => window.__ready")

        for idx, ts in enumerate(times):
            await page.evaluate("(t) => window.__seek(t)", ts)
            await page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
            raw = await page.screenshot(type="jpeg", quality=93)
            im = Image.open(io.BytesIO(raw)).resize((480, 270), Image.Resampling.LANCZOS)
            x, y = (idx % 4) * 480, (idx // 4) * 270
            sheet.paste(im, (x, y))
            draw.rectangle([x, y, x + 114, y + 23], fill=(0, 0, 0))
            draw.text((x + 8, y + 5), f"t={ts:5.2f}s", fill=(255, 255, 255))

        await browser.close()
    srv.shutdown()

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, quality=94)
    print(f"16-FRAME QA STILLS SAVED: {out_jpg} | errors={len(errors)}", flush=True)
    for e in errors:
        print("ERR:", e, flush=True)


async def render_worker(wid: int, browser, url: str, indices: list, stats: dict):
    dt = 1.0 / FPS
    half_shutter = 0.5 * dt * (SHUTTER_DEG / 360.0)
    await asyncio.sleep(wid * 0.3)
    page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    page.on("pageerror", lambda err: print(f"[W{wid} ERR] {err}", flush=True))
    await page.goto(url, wait_until="load", timeout=45000)
    await page.evaluate("() => window.__ready")

    for f in indices:
        out_p = FRAMES_DIR / f"f_{f:04d}.jpg"
        t_c = f / float(FPS)
        t0, t1 = max(0.0, t_c - half_shutter), min(DUR, t_c + half_shutter)
        mot = await page.evaluate("([a,b]) => window.__motion ? window.__motion(a,b) : 0", [t0, t1])

        if crosses_cut(t0, t1) or mot < 25.0:
            n_samp = 1
        elif mot > 110.0:
            n_samp = 5
        else:
            n_samp = 4

        if n_samp == 1:
            await page.evaluate("(t) => window.__seek(t)", t_c)
            await page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
            out_p.write_bytes(await page.screenshot(type="jpeg", quality=94))
            stats["captures"] += 1
        else:
            acc = np.zeros((H, W, 3), dtype=np.float32)
            for k in range(n_samp):
                tk = t0 + (t1 - t0) * ((k + 0.5) / n_samp)
                await page.evaluate("(t) => window.__seek(t)", tk)
                await page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                acc += SRGB_TO_LIN[decode_rgb(await page.screenshot(type="jpeg", quality=94))]
                stats["captures"] += 1
            mean_lin = np.clip(acc / n_samp, 0.0, 1.0)
            Image.fromarray(LIN_TO_SRGB[(mean_lin * 65535.0).astype(np.int32)]).save(out_p, format="JPEG", quality=94)

        stats["done"] += 1
        if stats["done"] % 90 == 0 or stats["done"] == TOTAL_FRAMES:
            el = time.time() - stats["t0"]
            fps_now = stats["done"] / max(el, 0.1)
            print(
                f"[AETHER EDIT] {stats['done']:3d}/{TOTAL_FRAMES} ({100*stats['done']/TOTAL_FRAMES:5.1f}%) | "
                f"{fps_now:4.1f} fps | {stats['captures']} caps | {el:.1f}s",
                flush=True,
            )

    await page.close()


async def render_full(out_mp4: Path, frame_range: tuple = None):
    if frame_range is None:
        if FRAMES_DIR.exists():
            shutil.rmtree(FRAMES_DIR)
        FRAMES_DIR.mkdir(parents=True, exist_ok=True)
        target_indices = list(range(TOTAL_FRAMES))
    else:
        FRAMES_DIR.mkdir(parents=True, exist_ok=True)
        target_indices = list(range(frame_range[0], min(TOTAL_FRAMES, frame_range[1] + 1)))

    srv, port = start_server()
    url = f"http://127.0.0.1:{port}/video_edit/comp.html"
    buckets = [target_indices[w::WORKERS] for w in range(WORKERS)]
    stats = {"done": 0, "captures": 0, "t0": time.time()}

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge",
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=d3d11",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--disable-gpu-sandbox",
            ],
        )
        await asyncio.gather(*(render_worker(w, browser, url, buckets[w], stats) for w in range(WORKERS)))
        await browser.close()
    srv.shutdown()

    el = time.time() - stats["t0"]
    print(f"All {TOTAL_FRAMES} frames rendered in {el:.1f}s ({stats['captures']} captures). Muxing H.264 + AAC...", flush=True)

    ffmpeg_exe = shutil.which("ffmpeg") or r"C:\Users\Administrator\nodejs\ffmpeg.exe"
    cmd = [
        ffmpeg_exe, "-y", "-v", "warning",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "f_%04d.jpg"),
        "-i", str(AUDIO_WAV),
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)

    # Also save high-impact Bilibili cover thumbnail at t=9.10s (frame 273)
    cover_src = FRAMES_DIR / f"f_{int(9.10 * FPS):04d}.jpg"
    cover_dst = out_mp4.parent / "aether_gt_v8_bilibili_cover.jpg"
    if cover_src.exists():
        shutil.copy2(cover_src, cover_dst)

    meta = {
        "fps": FPS,
        "width": W,
        "height": H,
        "frames": TOTAL_FRAMES,
        "duration": DUR,
        "shutter_deg": SHUTTER_DEG,
        "captures": stats["captures"],
        "render_seconds": round(el, 2),
        "output": str(out_mp4),
    }
    Path(str(out_mp4).replace(".mp4", ".render.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"FILM MASTER COMPLETE: {out_mp4} ({mb:.2f} MB in {el:.1f}s)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--range", type=str, default=None, help="Optional start,end frame indices to patch")
    args = ap.parse_args()
    if args.stills:
        asyncio.run(render_stills(args.stills))
    else:
        fr = tuple(int(x) for x in args.range.split(",")) if args.range else None
        asyncio.run(render_full(args.out, frame_range=fr))
