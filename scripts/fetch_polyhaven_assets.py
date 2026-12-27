"""
Downloads CC0-licensed PBR texture sets (1K diffuse, normal_gl, roughness) and 5 cinematic 1K HDRIs
from Poly Haven (https://polyhaven.com/license - CC0 1.0 Public Domain) into web/assets/polyhaven/
so both Blender 5.3 Cycles OptiX and Three.js WebGL (previz_v3.html) share the exact same physical assets.
"""

import json
import os
import time
import urllib.request

PROJ_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJ_DIR, "web", "assets", "polyhaven")
HEADERS = {"User-Agent": "AetherGTV8-Visualizer/1.0"}

TEXTURES = [
    "asphalt_pit_lane",
    "asphalt_02",
    "precast_concrete_wall",
    "concrete_floor_painted",
    "marble_tiles",
    "oak_veneer_01",
    "metal_plate_02",
]

HDRIS = [
    "aerodynamics_workshop",
    "shanghai_bund",
    "kiara_6_afternoon",
    "golden_bay",
    "night_bridge",
]


def fetch_json(url: str) -> dict:
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))


def download_file(url: str, dst: str):
    if os.path.exists(dst) and os.path.getsize(dst) > 1024:
        print(f"  [CACHED] {os.path.relpath(dst, PROJ_DIR)}")
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = resp.read()
            with open(dst, "wb") as f:
                f.write(data)
            print(f"  [OK] {os.path.relpath(dst, PROJ_DIR)} ({len(data) / 1024:.1f} KB)")
            return
        except Exception as e:
            if attempt == 3:
                raise
            print(f"  [RETRY {attempt + 1}] {os.path.basename(dst)}: {e}")
            time.sleep(1.5 * (attempt + 1))


def pick_map_url(files_json: dict, map_keys: list, res="1k"):
    for mk in map_keys:
        node = files_json.get(mk)
        if not isinstance(node, dict):
            continue
        rnode = node.get(res) or node.get("2k")
        if not isinstance(rnode, dict):
            continue
        for fmt in ("jpg", "png"):
            if fmt in rnode and "url" in rnode[fmt]:
                return rnode[fmt]["url"], fmt
    return None, None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {"license": "CC0 1.0 Public Domain (Poly Haven)", "textures": {}, "hdris": {}}

    print("=== Downloading Poly Haven CC0 PBR Texture Packs (1K) ===")
    for name in TEXTURES:
        info = fetch_json(f"https://api.polyhaven.com/files/{name}")
        tdir = os.path.join(OUT_DIR, "textures", name)
        entry = {"source": f"https://polyhaven.com/a/{name}", "maps": {}}
        for role, candidates in [
            ("diff", ["Diffuse", "col"]),
            ("nor_gl", ["nor_gl"]),
            ("rough", ["Rough", "rough_ao"]),
        ]:
            url, fmt = pick_map_url(info, candidates, res="1k")
            if url:
                dst = os.path.join(tdir, f"{name}_{role}.{fmt}")
                download_file(url, dst)
                entry["maps"][role] = f"./assets/polyhaven/textures/{name}/{name}_{role}.{fmt}"
        manifest["textures"][name] = entry

    print("=== Downloading Poly Haven CC0 Cinematic HDRIs (1K .hdr) ===")
    for name in HDRIS:
        info = fetch_json(f"https://api.polyhaven.com/files/{name}")
        hdri_node = info.get("hdri", {}).get("1k", {}).get("hdr")
        if hdri_node and "url" in hdri_node:
            dst = os.path.join(OUT_DIR, "hdris", f"{name}_1k.hdr")
            download_file(hdri_node["url"], dst)
            manifest["hdris"][name] = {
                "source": f"https://polyhaven.com/a/{name}",
                "path": f"./assets/polyhaven/hdris/{name}_1k.hdr",
            }

    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== Saved CC0 Asset Manifest: {manifest_path} ===")


if __name__ == "__main__":
    main()
