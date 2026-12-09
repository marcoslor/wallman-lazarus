#!/usr/bin/env python3
"""Builds the wallpaper preview images bundled in the app from the WallManAssets originals.

Every `previewRes` named in the wallpaper catalog (Wallpaper.kt, WallpaperPacks.kt) gets two WebP files:

  previews/thumb/<name>.webp  short side 540 px: gallery cards, variant picker, palette extraction
  previews/full/<name>.webp   short side 1080 px: details poster and featured carousel

`<name>_night.webp` files are night shots of live wallpapers written by make_motion_clips.py;
they are left alone.

Usage: python3 docs/tools/make_preview_assets.py /path/to/WallManAssets
"""
import os
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "common/wallpapers/api/src/commonMain/kotlin/com/colorata/wallman/wallpapers"
OUT = ROOT / "common/wallpapers/ui/src/androidMain/assets/previews"
TIERS = {"thumb": (540, 78), "full": (1080, 80)}

# Preview names whose original in WallManAssets has a different file name.
SOURCE_ALIASES = {
    "p4_doodle_preview": "p4_doodle_v1_black",
    "p4_sights_preview": "p4_sights_v1_preview",
    "p5_converyor_preview": "p5_conveyor_preview",
    "p6_ext_boat_orchid": "p6_ext_boat_orchid_preview",
}


def catalog_names():
    names = set()
    for f in ("Wallpaper.kt", "WallpaperPacks.kt"):
        src = (CATALOG / f).read_text()
        names |= set(re.findall(r'previewRes\s*=\s*"([^"]+)"', src))
        # staticWallpaper("name") / lightDarkStaticWallpaper("name") use the name as preview.
        for light_dark, name in re.findall(r'(lightDark)?[sS]taticWallpaper\("([^"]+)"', src):
            names |= {name + "_light", name + "_dark"} if light_dark else {name}
    return names


def main(assets: Path):
    sources = {}
    for f in assets.glob("*/*"):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg"):
            sources.setdefault(f.stem, f)
    names = sorted(catalog_names())
    missing = [n for n in names if SOURCE_ALIASES.get(n, n) not in sources]
    if missing:
        sys.exit(f"No original for: {missing}")
    for tier in TIERS:
        (OUT / tier).mkdir(parents=True, exist_ok=True)
        for old in (OUT / tier).glob("*.webp"):
            if old.stem.removesuffix("_night") not in names:
                old.unlink()
    for name in names:
        image = Image.open(sources[SOURCE_ALIASES.get(name, name)]).convert("RGB")
        for tier, (short_side, quality) in TIERS.items():
            w, h = image.size
            scale = min(1.0, short_side / min(w, h))
            out = image if scale == 1 else image.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            out.save(OUT / tier / f"{name}.webp", "WEBP", quality=quality, method=6)
    print(f"{len(names)} previews written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/dev/WallManAssets")))
