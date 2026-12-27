"""
Generates restrained, ultra-clean OEM luxury supercar branding textures (2K RGBA)
shared 1:1 between Blender Cycles and Three.js WebGL glTF:
  1. wing_mainplane_aether.png (2048x512) - Subtle wide-tracked satin-platinum 'AETHER' on carbon wing
  2. tire_sidewall_aether.png  (2048x256) - Understated matte light-grey 'PILOT SPORT · GT3' tire sidewall
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
OUT_DIR = PROJECT_DIR / "web" / "assets" / "branding"
OUT_DIR.mkdir(parents=True, exist_ok=True)

LEGACY_FILES = [
    "sunstrip_aether_racing.png",
    "wing_endplate_gtv8.png",
    "side_door_livery.png",
]


def load_luxury_font(size: int):
    win_fonts = Path(r"C:\Windows\Fonts")
    # Static clean modern geometric sans-serif first (matches 3D cast-metal wordmark 1:1)
    for fn in [
        "HarmonyOS_Sans_SC_Medium.ttf",
        "HarmonyOS_Sans_SC_Regular.ttf",
        "bahnschrift.ttf",
        "MiSans-Regular.otf",
        "segoeui.ttf",
    ]:
        p = win_fonts / fn
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def draw_tracked_text(draw: ImageDraw.ImageDraw, text: str, cx: float, cy: float, font, fill, tracking: float = 0.0):
    widths = []
    for ch in text:
        if ch == " ":
            widths.append(font.size * 0.34)
        else:
            bbox = draw.textbbox((0, 0), ch, font=font)
            widths.append(bbox[2] - bbox[0])
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = cx - total_w * 0.5
    for ch, w in zip(text, widths):
        if ch != " ":
            draw.text((x + w * 0.5, cy), ch, font=font, fill=fill, anchor="mm")
        x += w + tracking


def make_wing_mainplane():
    """Ultra-clean factory OEM satin-silver wide-tracked 'A E T H E R' over raw carbon weave."""
    w, h = 2048, 512
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Pure typographic restraint (Porsche GT3 RS / Ferrari 499P style — ZERO red ticks or stripes!)
    f_brand = load_luxury_font(176)
    draw_tracked_text(
        d,
        "AETHER",
        w * 0.5,
        h * 0.51,
        f_brand,
        fill=(220, 226, 235, 208),
        tracking=92,
    )
    img.save(OUT_DIR / "wing_mainplane_aether.png")


def make_tire_sidewall():
    """Restrained low-contrast matte OEM motorsport tire sidewall stencil (zero red cartoon chevrons!)."""
    w, h = 2048, 256
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    f_tire = load_luxury_font(86)
    draw_tracked_text(
        d,
        "PILOT SPORT   ·   GT3",
        w * 0.5,
        h * 0.52,
        f_tire,
        fill=(192, 198, 206, 168),
        tracking=24,
    )
    img.save(OUT_DIR / "tire_sidewall_aether.png")


def make_cockpit_dash_hud():
    """Crisp 1024x512 FIA GT3 MoTeC digital instrument cluster HUD (RPM bar, gear, speed, temps)."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (7, 10, 15))
    d = ImageDraw.Draw(img)

    # Outer carbon/dark bezel border + subtle inner grid lines
    d.rectangle([8, 8, w - 8, h - 8], outline=(38, 64, 88), width=4)
    d.line([(28, 126), (w - 28, 126)], fill=(30, 52, 72), width=3)
    d.line([(28, 396), (w - 28, 396)], fill=(30, 52, 72), width=3)
    d.line([(295, 138), (295, 386)], fill=(24, 42, 60), width=2)
    d.line([(729, 138), (729, 386)], fill=(24, 42, 60), width=2)

    # Top curved-style GT3 RPM LED bargraph (24 illuminated segments: green -> amber -> redline crimson!)
    n_seg = 24
    for i in range(n_seg):
        sx0 = 34 + i * 40
        sx1 = sx0 + 30
        sy0 = 34 + int(22 * ((1.0 - i / (n_seg - 1)) ** 1.6))
        sy1 = 108
        if i < 12:
            col = (34, 224, 118)
        elif i < 18:
            col = (255, 180, 32)
        elif i < 22:
            col = (245, 38, 52)
        else:
            col = (45, 55, 70)
        d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=4, fill=col)

    f_gear = load_luxury_font(196)
    f_spd = load_luxury_font(86)
    f_med = load_luxury_font(34)
    f_sm = load_luxury_font(24)

    # Center prominent gear indicator + digital speed
    d.rounded_rectangle([392, 146, 632, 378], radius=14, fill=(14, 22, 34), outline=(56, 189, 248), width=3)
    d.text((512, 248), "5", font=f_gear, fill=(242, 248, 255), anchor="mm")
    d.text((512, 352), "284 KM/H", font=f_med, fill=(56, 189, 248), anchor="mm")

    # Left column: Boost, Oil, Water, Fuel telemetry readouts
    left_rows = [
        ("RPM", "8,420", (245, 65, 75)),
        ("BOOST", "1.88 BAR", (56, 189, 248)),
        ("OIL T", "94 °C", (242, 248, 255)),
        ("WATER", "86 °C", (242, 248, 255)),
    ]
    for idx, (k, v, c) in enumerate(left_rows):
        yy = 166 + idx * 58
        d.text((44, yy), k, font=f_sm, fill=(128, 152, 178), anchor="lm")
        d.text((276, yy), v, font=f_med, fill=c, anchor="rm")

    # Right column: Lap delta, Brake Bias, TC, ABS modes
    right_rows = [
        ("DELTA", "-0.412", (34, 224, 118)),
        ("B-BIAS", "56.5 %", (255, 180, 32)),
        ("TC / ABS", "2  /  3", (56, 189, 248)),
        ("MAP", "RACE V8", (245, 65, 75)),
    ]
    for idx, (k, v, c) in enumerate(right_rows):
        yy = 166 + idx * 58
        d.text((748, yy), k, font=f_sm, fill=(128, 152, 178), anchor="lm")
        d.text((982, yy), v, font=f_med, fill=c, anchor="rm")

    # Bottom status bar: 4-corner tire pressure & temperature cells
    for idx, (lbl, bx, col) in enumerate([
        ("FL  92°C  2.05", 42, (34, 210, 120)),
        ("FR  94°C  2.06", 282, (34, 210, 120)),
        ("RL  98°C  2.02", 522, (255, 175, 38)),
        ("RR  97°C  2.03", 762, (255, 175, 38)),
    ]):
        d.rounded_rectangle([bx, 416, bx + 220, 480], radius=8, fill=(16, 26, 38), outline=col, width=3)
        d.text((bx + 110, 448), lbl, font=f_sm, fill=(235, 242, 250), anchor="mm")

    img.save(OUT_DIR / "cockpit_dash_hud.png")


def make_cockpit_center_hud():
    """Crisp 1024x512 GT3 center-console telemetry & Tokyo Wangan circuit map screen."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (8, 12, 18))
    d = ImageDraw.Draw(img)

    # Subtle telemetry grid
    for gx in range(0, w, 48):
        d.line([(gx, 0), (gx, h)], fill=(15, 24, 36), width=1)
    for gy in range(0, h, 48):
        d.line([(0, gy), (w, gy)], fill=(15, 24, 36), width=1)

    d.rectangle([10, 10, w - 10, h - 10], outline=(46, 98, 138), width=4)
    d.rectangle([14, 14, w - 14, 68], fill=(14, 28, 44))
    f_hd = load_luxury_font(28)
    f_md = load_luxury_font(32)
    f_sm = load_luxury_font(22)
    d.text((34, 41), "AETHER GT-V8  //  LIVE CHASSIS & AERO TELEMETRY", font=f_hd, fill=(168, 225, 255), anchor="lm")
    d.text((w - 34, 41), "DRS ACTIVE", font=f_hd, fill=(245, 52, 68), anchor="rm")

    # Left half: stylized Tokyo C1 / Wangan circuit map with glowing blue trace & red car marker
    pts = [
        (110, 145), (270, 118), (435, 155), (460, 265),
        (395, 365), (455, 435), (290, 458), (135, 415),
        (82, 305), (155, 245), (110, 145),
    ]
    d.line(pts, fill=(40, 195, 255), width=8, joint="curve")
    d.ellipse([258, 106, 282, 130], fill=(255, 45, 62), outline=(255, 255, 255), width=3)
    d.text((265, 290), "C1 WANGAN", font=f_md, fill=(110, 165, 200), anchor="mm")

    # Right half: Aero downforce bars & G-Force friction circle
    d.ellipse([580, 115, 760, 295], outline=(48, 128, 175), width=3)
    d.ellipse([625, 160, 715, 250], outline=(32, 72, 102), width=2)
    d.line([(670, 115), (670, 295)], fill=(30, 62, 88), width=2)
    d.line([(580, 205), (760, 205)], fill=(30, 62, 88), width=2)
    d.ellipse([695, 142, 717, 164], fill=(255, 65, 75))
    d.text((670, 318), "1.82 G  LATERAL", font=f_sm, fill=(225, 238, 250), anchor="mm")

    # Right-far bars: Suspension travel & Brake temp
    for idx, (lbl, frac, col) in enumerate([
        ("SUSP FL", 0.72, (56, 189, 248)),
        ("SUSP FR", 0.68, (56, 189, 248)),
        ("BRAKE F", 0.88, (255, 92, 42)),
        ("AERO DF", 0.92, (34, 224, 118)),
    ]):
        yy = 128 + idx * 54
        d.text((796, yy), lbl, font=f_sm, fill=(155, 182, 208), anchor="lm")
        d.rounded_rectangle([796, yy + 18, 986, yy + 36], radius=4, fill=(20, 30, 44))
        d.rounded_rectangle([796, yy + 18, 796 + int(190 * frac), yy + 36], radius=4, fill=col)

    d.rounded_rectangle([540, 365, 986, 476], radius=10, fill=(14, 22, 34), outline=(42, 74, 102), width=2)
    d.text((562, 400), "4.0L HOT-V8 TWIN-TURBO  |  810 PS", font=f_sm, fill=(255, 192, 92), anchor="lm")
    d.text((562, 442), "DIFF LOCK: 48%  |  EXHAUST: RACE", font=f_sm, fill=(165, 215, 248), anchor="lm")

    img.save(OUT_DIR / "cockpit_center_hud.png")


if __name__ == "__main__":
    for old_name in LEGACY_FILES:
        old_path = OUT_DIR / old_name
        if old_path.exists():
            old_path.unlink()
            print(f"  [REMOVED] {old_name}")
    make_wing_mainplane()
    make_tire_sidewall()
    make_cockpit_dash_hud()
    make_cockpit_center_hud()
    for p in sorted(OUT_DIR.glob("*.png")):
        print(f"  [OK] {p.name:30s} ({p.stat().st_size / 1024:.1f} KB)")
