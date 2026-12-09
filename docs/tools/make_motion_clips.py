#!/usr/bin/env python3
"""Turns recordings of the live wallpapers into the app's motion previews.

Each `<previewRes>.mkv` in RAW is the system's live wallpaper preview recorded on its own
1080x2340 virtual display (no status or navigation bar) from before the picker opens, with the
picker's info sheet hidden before the wallpaper draws, so it holds the wallpaper's start
animation. For each one this:

  1. crops away the picker's top bar (back arrow and preview toggle, UI_TOP rows);
  2. starts once the picker has faded the preview in over its loading spinner (PICKER_FADE
     after the first lit frame), so the wallpaper's own start animation opens the clip;
  3. center-crops to the aspect ratio of the wallpaper's still preview, so clip and still cover
     the poster identically;
  4. keeps INTRO seconds (the start animation, played once) followed by a LOOP-second loop. The
     loop's last FADE seconds cross-fade into the frames just before the loop starts, so the end
     runs seamlessly back into the loop's first frame, and the intro runs straight into the loop;
  5. encodes HEVC at 720 px wide with a keyframe every half second (exact seeks are cheap for the
     app's scrub to the still frame; the loop starts on a keyframe);
  6. finds the loop frame that looks most like the still preview.

Writes OUT/<previewRes>.mp4 and assets/previews/motion.json:
  {"base": URL, "clips": {name: {"intro": ms, "still": ms, "duration": ms}}}

Some live wallpapers follow the system's dark theme, and their still previews show the light look.
Recordings of those made in dark mode go in NIGHT_DIR, under the same names. Each becomes
OUT/<previewRes>_night.mp4, resting on the same moment as the day clip, plus a night shot of that
frame (previews/{thumb,full}/<previewRes>_night.webp) for the poster, and a "night" entry in the
wallpaper's clip: {"file": ..., "intro": ms, "still": ms, "duration": ms}.

Usage: python3 docs/tools/make_motion_clips.py RAW_DIR OUT_DIR [NIGHT_DIR]
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from PIL import Image, ImageChops, ImageStat

from make_preview_assets import TIERS

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "common/wallpapers/ui/src/androidMain/assets/previews"
BASE_URL = "https://github.com/marcoslor/WallManAssets/releases/download/previews-v1/"
INTRO, LOOP, FADE, FPS, WIDTH = 5.0, 6.0, 0.8, 30, 720
# Rows of the 1080x2340 recording covered by the picker's top bar.
UI_TOP, UI_BOTTOM = 140, 0
# The picker cross-fades from its loading spinner to the preview in about 0.2 s.
PICKER_FADE = 0.25


def run(*args):
    subprocess.run(args, check=True, capture_output=True)


def band(aspect: float) -> str:
    return (f"crop=iw:ih-{UI_TOP + UI_BOTTOM}:0:{UI_TOP},"
            f"crop='if(gt(iw/ih,{aspect}),ih*{aspect},iw)':'if(gt(iw/ih,{aspect}),ih,iw/{aspect})'")


def first_drawn_frame(raw: Path, aspect: float) -> float:
    """Seconds into the recording where the wallpaper starts. Until then the display is black
    apart from the picker's spinner (middle) and, briefly, its info sheet (bottom), so only the
    top 60% of the frame outside the spinner is looked at; the picker then fades the preview in
    over the spinner. Falls back to 1 s for a wallpaper too dark to tell."""
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-t", "5", "-i", str(raw), "-vf", f"{band(aspect)},fps=20,scale=90:-2,format=gray",
            f"{tmp}/%04d.png")
        for i, f in enumerate(sorted(Path(tmp).glob("*.png"))):
            im = Image.open(f)
            w, h = im.size
            lit = area = 0
            for (x, y), v in zip(((x, y) for y in range(h) for x in range(w)), im.getdata()):
                if y > h * 0.6 or (abs(x - w / 2) < w * 0.15 and abs(y - h / 2) < h * 0.1):
                    continue
                area += 1
                lit += v > 10
            if lit > area * 0.2:
                return i / 20 + PICKER_FADE
    return 1.0


def encode(raw: Path, out: Path, aspect: float, start: float):
    total = INTRO + LOOP
    graph = (f"[0:v]{band(aspect)},scale={WIDTH}:-2:flags=lanczos,fps={FPS},format=yuv420p,"
             # scrcpy only writes frames that change: hold the last one for still wallpapers.
             f"tpad=stop_mode=clone:stop_duration={INTRO + LOOP},split=3[a][b][c];"
             f"[a]trim=0:{total - FADE},setpts=PTS-STARTPTS[body];"
             f"[b]trim={total - FADE}:{total},setpts=PTS-STARTPTS[tail];"
             f"[c]trim={INTRO - FADE}:{INTRO},setpts=PTS-STARTPTS[lead];"
             f"[tail][lead]xfade=transition=fade:duration={FADE}:offset=0,format=yuv420p[seam];"
             f"[body][seam]concat=n=2:v=1[v]")
    run("ffmpeg", "-y", "-ss", f"{start:.2f}", "-t", str(total + 0.3), "-i", str(raw),
        "-filter_complex", graph, "-map", "[v]", "-an",
        "-c:v", "libx265", "-preset", "slow", "-crf", "28", "-tag:v", "hvc1",
        "-x265-params", f"keyint={FPS // 2}:min-keyint={FPS // 2}:scenecut=0:log-level=error",
        "-movflags", "+faststart", str(out))


def still_frame_ms(clip: Path, still: Image.Image) -> int:
    """The loop frame closest to the still (the start animation isn't a resting state)."""
    with tempfile.TemporaryDirectory() as tmp:
        # Not the cross-faded seam at the end: blended frames are softer and score unfairly well.
        run("ffmpeg", "-ss", str(INTRO), "-t", str(LOOP - FADE), "-i", str(clip),
            "-vf", "fps=10,scale=96:-2", f"{tmp}/%04d.png")
        frames = sorted(Path(tmp).glob("*.png"))
        target = still.resize(Image.open(frames[0]).size, Image.BILINEAR).convert("RGB")
        scores = [sum(ImageStat.Stat(ImageChops.difference(Image.open(f).convert("RGB"), target)).mean)
                  for f in frames]
    best = min(range(len(scores)), key=scores.__getitem__)
    return round(INTRO * 1000 + best * 100)


def write_night_shot(raw: Path, name: str, aspect: float, at: float):
    """The night clip's resting frame, from the full-resolution recording, in both preview tiers."""
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-ss", f"{at:.3f}", "-i", str(raw), "-vf", band(aspect), "-frames:v", "1",
            f"{tmp}/still.png")
        image = Image.open(f"{tmp}/still.png").convert("RGB")
    for tier, (short_side, quality) in TIERS.items():
        w, h = image.size
        scale = min(1.0, short_side / min(w, h))
        out = image if scale == 1 else image.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        out.save(ASSETS / tier / f"{name}_night.webp", "WEBP", quality=quality, method=6)


def clip(raw: Path, out: Path, aspect: float):
    """Encodes [raw] into [out] unless that is up to date."""
    if not out.exists() or out.stat().st_mtime < raw.stat().st_mtime:
        encode(raw, out, aspect, first_drawn_frame(raw, aspect))


def main(raw_dir: Path, out_dir: Path, night_dir: Optional[Path] = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = {}
    for raw in sorted(raw_dir.glob("*.mkv")):
        name = raw.stem
        still = Image.open(ASSETS / "thumb" / f"{name}.webp")
        aspect = still.width / still.height
        out = out_dir / f"{name}.mp4"
        clip(raw, out, aspect)
        clips[name] = {
            "intro": round(INTRO * 1000),
            "still": still_frame_ms(out, still),
            "duration": round((INTRO + LOOP) * 1000),
        }
        print(f"{name}: still at {clips[name]['still']} ms, {out.stat().st_size // 1024} KB")
        night = night_dir and night_dir / raw.name
        if night and night.exists():
            night_out = out_dir / f"{name}_night.mp4"
            clip(night, night_out, aspect)
            start = first_drawn_frame(night, aspect)
            write_night_shot(night, name, aspect, start + clips[name]["still"] / 1000)
            clips[name]["night"] = {**clips[name], "file": night_out.name}
            print(f"{name}: night clip, {night_out.stat().st_size // 1024} KB")
    manifest = {"base": BASE_URL, "clips": clips}
    (ASSETS / "motion.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"{len(clips)} clips; manifest written")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
