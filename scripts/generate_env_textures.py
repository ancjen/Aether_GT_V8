"""
Generates shared crisp graphic textures under web/assets/polyhaven/custom/ used identically
by BOTH Blender 5.3 Cycles OptiX and Three.js WebGL (previz_v3.html):
  1. tokyo_win_warm.png & tokyo_win_cool.png (72% dark reflective glass + 28% varied lit office windows)
  2. tokyo_c1_sign.png (authentic Tokyo Shuto Expressway C1 green overhead route gantry sign)
  3. hangar_telemetry_screen.png (GT3 telemetry graphs, track map & sector lap HUD)
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJ_DIR, "web", "assets", "polyhaven", "custom")


def make_skyscraper_windows(filename: str, warm: bool, seed: int):
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (6, 9, 15))
    draw = ImageDraw.Draw(img)
    rng = random.Random(seed)

    cols, rows = 20, 32
    cw, ch = w / cols, h / rows
    for r in range(rows):
        # Dark mechanical floors every 8 stories
        if r % 8 == 0:
            draw.rectangle([0, int(r * ch), w, int((r + 1) * ch)], fill=(4, 6, 10))
            continue
        floor_prob = rng.uniform(0.12, 0.40)
        for c in range(cols):
            x0, y0 = int(c * cw) + 5, int(r * ch) + 5
            x1, y1 = int((c + 1) * cw) - 5, int((r + 1) * ch) - 5
            if rng.random() < floor_prob:
                b = rng.uniform(0.38, 1.0)
                if warm:
                    if rng.random() < 0.14:
                        col = (int(120 * b), int(205 * b), int(255 * b))
                    else:
                        col = (int(255 * b), int(rng.randint(155, 215) * b), int(rng.randint(65, 130) * b))
                else:
                    if rng.random() < 0.16:
                        col = (int(255 * b), int(185 * b), int(95 * b))
                    else:
                        col = (int(rng.randint(115, 200) * b), int(rng.randint(190, 238) * b), int(255 * b))
                draw.rectangle([x0, y0, x1, y1], fill=col)
            else:
                # Subtle dark architectural glass pane
                v = rng.randint(8, 16)
                draw.rectangle([x0, y0, x1, y1], fill=(v, v + 3, v + 8))

    img.save(os.path.join(OUT_DIR, filename))
    print(f"  [OK] {filename}")


def load_font(size: int):
    for fp in [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_tokyo_c1_sign(filename: str):
    w, h = 1024, 384
    img = Image.new("RGB", (w, h), (8, 86, 48))
    draw = ImageDraw.Draw(img)

    # Crisp white outer border
    draw.rectangle([18, 18, w - 18, h - 18], outline=(242, 248, 244), width=12)
    # Red C1 shield badge
    draw.rectangle([56, 54, 212, 168], fill=(214, 38, 38), outline=(255, 255, 255), width=6)

    f_big = load_font(68)
    f_jp = load_font(62)
    f_en = load_font(38)

    draw.text((88, 72), "C1", fill=(255, 255, 255), font=f_big)
    draw.text((242, 62), "都心環状線 · 湾岸線", fill=(255, 255, 255), font=f_jp)
    draw.text((246, 150), "SHIBUYA   GINZA   BAYSHORE   WANGAN", fill=(215, 245, 228), font=f_en)

    # Downward lane arrows
    for ax in (256, 556, 836):
        draw.rectangle([ax - 14, 232, ax + 14, 298], fill=(255, 255, 255))
        draw.polygon([(ax - 44, 292), (ax + 44, 292), (ax, 344)], fill=(255, 255, 255))

    img.save(os.path.join(OUT_DIR, filename))
    print(f"  [OK] {filename}")


def make_hangar_telemetry(filename: str):
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (6, 11, 18))
    draw = ImageDraw.Draw(img)

    # Subtle grid
    for x in range(0, w, 32):
        draw.line([(x, 0), (x, h)], fill=(14, 26, 40), width=1)
    for y in range(0, h, 32):
        draw.line([(0, y), (w, y)], fill=(14, 26, 40), width=1)

    # Header bar
    draw.rectangle([0, 0, w, 54], fill=(12, 24, 38))
    draw.rectangle([0, 52, w, 56], fill=(20, 175, 235))
    f_hd = load_font(26)
    f_sm = load_font(20)
    draw.text((24, 12), "AETHER GT-V8  //  FIA GT3 WIND-TUNNEL TELEMETRY  //  BAY 08", fill=(180, 235, 255), font=f_hd)

    # Left panel: stylized circuit trace & telemetry bars
    draw.rectangle([28, 80, 450, 480], outline=(35, 95, 130), width=2)
    pts = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        r = 115 + 32 * math.sin(a * 3) + 18 * math.cos(a * 2)
        pts.append((240 + r * 1.25 * math.cos(a), 280 + r * 0.85 * math.sin(a)))
    draw.line(pts + [pts[0]], fill=(30, 195, 255), width=6)
    draw.ellipse([pts[6][0] - 8, pts[6][1] - 8, pts[6][0] + 8, pts[6][1] + 8], fill=(255, 50, 65))
    draw.text((48, 94), "SECTOR 1: 28.412s  |  AERO DF: 1140 kg", fill=(130, 210, 245), font=f_sm)

    # Right top panel: V8 Hot-V torque & boost wave curves
    draw.rectangle([476, 80, 996, 285], outline=(35, 95, 130), width=2)
    draw.text((494, 92), "4.0L HOT-V8 TWIN-TURBO  |  RPM: 8,450  |  BOOST: 1.85 BAR", fill=(255, 190, 95), font=f_sm)
    wave1, wave2 = [], []
    for i in range(60):
        px = 496 + i * 8
        py1 = 250 - int(105 * (0.2 + 0.78 * math.sin(i / 60.0 * math.pi * 0.82)))
        py2 = 258 - int(80 * (0.3 + 0.65 * (1 - math.exp(-i / 18.0))))
        wave1.append((px, py1))
        wave2.append((px, py2))
    draw.line(wave1, fill=(255, 65, 80), width=4)
    draw.line(wave2, fill=(45, 210, 255), width=4)

    # Right bottom panel: 4-tire thermal blocks & brake rotor temps
    draw.rectangle([476, 305, 996, 480], outline=(35, 95, 130), width=2)
    draw.text((494, 316), "TIRE & CARBON-CERAMIC ROTOR THERMAL MATRIX", fill=(160, 225, 250), font=f_sm)
    for idx, (lbl, bx, col) in enumerate([
        ("FL  92C", 506, (255, 145, 35)),
        ("FR  94C", 626, (255, 120, 35)),
        ("RL  96C", 746, (255, 95, 40)),
        ("RR  95C", 866, (255, 110, 40)),
    ]):
        draw.rectangle([bx, 358, bx + 92, 448], fill=col, outline=(255, 230, 190), width=2)
        draw.text((bx + 8, 392), lbl, fill=(10, 10, 14), font=f_sm)

    img.save(os.path.join(OUT_DIR, filename))
    print(f"  [OK] {filename}")


def make_tokyo_etc_sign(filename: str):
    w, h = 768, 384
    img = Image.new("RGB", (w, h), (8, 10, 14))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, w - 12, h - 12], outline=(52, 65, 85), width=10)
    draw.rectangle([36, 44, 246, 164], fill=(76, 29, 149), outline=(226, 232, 240), width=5)
    f_etc = load_font(68)
    f_jp = load_font(54)
    f_sub = load_font(44)
    f_warn = load_font(40)
    draw.text((76, 62), "ETC", fill=(255, 255, 255), font=f_etc)
    draw.text((274, 72), "湾岸線 · 路面湿潤", fill=(255, 176, 32), font=f_jp)
    draw.text((44, 200), "C1 BAYSHORE   EXPRESSWAY", fill=(56, 189, 248), font=f_sub)
    draw.text((44, 282), "RAIN CAUTION   >>>   OPEN ROAD", fill=(255, 56, 72), font=f_warn)
    img.save(os.path.join(OUT_DIR, filename))
    print(f"  [OK] {filename}")


def make_tokyo_neon_blade(filename: str):
    w, h = 256, 1024
    img = Image.new("RGB", (w, h), (7, 11, 22))
    draw = ImageDraw.Draw(img)
    draw.rectangle([14, 14, w - 14, h - 14], outline=(56, 189, 248), width=12)
    draw.rectangle([28, 30, w - 28, 126], fill=(14, 165, 233))
    f_top = load_font(46)
    f_kanji = load_font(86)
    draw.text((44, 48), "TOKYO", fill=(255, 255, 255), font=f_top)
    chars = ["首", "都", "高", "湾", "岸", "銀", "座"]
    cols = [(255, 59, 92), (56, 189, 248), (255, 184, 48)]
    for idx, ch in enumerate(chars):
        draw.text((84, 152 + idx * 116), ch, fill=cols[idx % 3], font=f_kanji)
    img.save(os.path.join(OUT_DIR, filename))
    print(f"  [OK] {filename}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    make_skyscraper_windows("tokyo_win_warm.png", warm=True, seed=9187)
    make_skyscraper_windows("tokyo_win_cool.png", warm=False, seed=4421)
    make_tokyo_c1_sign("tokyo_c1_sign.png")
    make_tokyo_etc_sign("tokyo_etc_sign.png")
    make_tokyo_neon_blade("tokyo_neon_blade.png")
    make_hangar_telemetry("hangar_telemetry_screen.png")


if __name__ == "__main__":
    main()
