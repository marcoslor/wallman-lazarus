#!/usr/bin/env python3
"""Turns raw screen recordings of the live wallpapers into the app's motion previews.

For every `<previewRes>.mp4` in RAW (a screen recording of the system's live wallpaper preview,
info sheet collapsed, as made by record_one.sh):

  0. drops the preview's top bar (status bar, back arrow, toggle) and the gesture handle;
  1. skips the first SKIP seconds (the engine warming up) and keeps LOOP + FADE seconds;
  2. center-crops to the aspect ratio of the wallpaper's still preview, so the clip and the
     still cover the poster identically;
  3. makes it loop seamlessly: the first FADE seconds cross-fade in from the frames that follow
     the loop's end;
  4. encodes HEVC (about 2 MB a clip) at 720 px wide with a keyframe every half second (cheap
     exact seeks for the app's scrub to the still frame);
  5. finds the frame that looks most like the still preview (`still` in the manifest).

Writes OUT/<previewRes>.mp4 and the app's assets/previews/motion.json.

Usage: python3 docs/tools/make_motion_clips.py RAW_DIR OUT_DIR
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "common/wallpapers/ui/src/androidMain/assets/previews"
BASE_URL = "https://github.com/marcoslor/WallManAssets/releases/download/previews-v1/"
SKIP, LOOP, FADE, FPS, WIDTH = 1.5, 6.0, 0.8, 30, 720
# Rows of the 1080x2340 recording covered by the preview's UI.
UI_TOP, UI_BOTTOM = 250, 40


def run(*args):
    subprocess.run(args, check=True, capture_output=True)


def encode(raw: Path, out: Path, aspect: float):
    crop = (f"crop=iw:ih-{UI_TOP + UI_BOTTOM}:0:{UI_TOP},"
            f"crop='if(gt(iw/ih,{aspect}),ih*{aspect},iw)':'if(gt(iw/ih,{aspect}),ih,iw/{aspect})',"
            f"scale={WIDTH}:-2:flags=lanczos,fps={FPS},format=yuv420p")
    graph = (f"[0:v]{crop},split[a][b];"
             f"[a]trim=0:{LOOP},setpts=PTS-STARTPTS[main];"
             f"[b]trim={LOOP}:{LOOP + FADE},setpts=PTS-STARTPTS[tail];"
             f"[tail][main]xfade=transition=fade:duration={FADE}:offset=0,format=yuv420p[v]")
    run("ffmpeg", "-y", "-ss", str(SKIP), "-t", str(LOOP + FADE + 0.2), "-i", str(raw),
        "-filter_complex", graph, "-map", "[v]", "-an",
        "-c:v", "libx265", "-preset", "slow", "-crf", "28", "-tag:v", "hvc1",
        "-x265-params", f"keyint={FPS // 2}:min-keyint={FPS // 2}:scenecut=0:log-level=error",
        "-movflags", "+faststart", str(out))


def still_frame_ms(clip: Path, still: Image.Image) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-i", str(clip), "-vf", "fps=10,scale=96:-2", f"{tmp}/%04d.png")
        frames = sorted(Path(tmp).glob("*.png"))
        target = still.resize(Image.open(frames[0]).size, Image.BILINEAR).convert("RGB")
        scores = [sum(ImageStat.Stat(ImageChops.difference(Image.open(f).convert("RGB"), target)).mean)
                  for f in frames]
    best = min(range(len(scores)), key=scores.__getitem__)
    return round(best * 100)


def main(raw_dir: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = {}
    for raw in sorted(raw_dir.glob("*.m[pk][4v]")):
        name = raw.stem
        still = Image.open(ASSETS / "thumb" / f"{name}.webp")
        out = out_dir / f"{name}.mp4"
        if not out.exists() or out.stat().st_mtime < raw.stat().st_mtime:
            encode(raw, out, still.width / still.height)
        clips[name] = {"still": still_frame_ms(out, still), "duration": round(LOOP * 1000)}
        print(f"{name}: still at {clips[name]['still']} ms, {out.stat().st_size // 1024} KB")
    manifest = {"base": BASE_URL, "clips": clips}
    (ASSETS / "motion.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"{len(clips)} clips; manifest written")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
