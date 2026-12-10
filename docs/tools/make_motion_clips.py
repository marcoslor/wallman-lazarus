#!/usr/bin/env python3
"""Turns recordings of the live wallpapers into the app's motion previews.

Each `<previewRes>.mkv` in RAW is the system's live wallpaper preview recorded on its own
1080x2340 virtual display (no status or navigation bar), with the system's animations off. The
picker opens and its info sheet is hidden; then the wallpaper's package is force-stopped and the
display's density nudged, so the picker is recreated with the sheet still hidden and binds a
brand-new wallpaper service. That service loads its scene from scratch, so the start animation plays
with nothing over it (the Breel engines only play it on a fresh load; with animations on, the
picker would also fade its loading overlay out over the first half second). For each recording:

  1. crops away the picker's top bar (back arrow and preview toggle, UI_TOP rows);
  2. starts on the fresh engine's first frame, the first one after the picker's last loading
     spinner, so the wallpaper's own start animation opens the clip;
  3. center-crops to the aspect ratio of the wallpaper's still preview, so clip and still cover
     the poster identically;
  4. closes the stalls of a freshly loaded engine during its start animation (MAX_INTRO_GAP);
  5. keeps INTRO seconds (the start animation, played once) followed by a LOOP-second loop. The
     loop's last FADE seconds cross-fade into the frames just before the loop starts, so the end
     runs seamlessly back into the loop's first frame, and the intro runs straight into the loop;
  6. encodes HEVC at 720 px wide with a keyframe every half second (exact seeks are cheap for the
     app's scrub to the still frame; the loop starts on a keyframe);
  7. finds the loop frame that looks most like the still preview.

Writes OUT/<previewRes>.mp4, the clip's opening frame as previews/opening/<previewRes>.webp (the
poster until playback starts, so the start is seamless), and assets/previews/motion.json:
  {"base": URL, "clips": {name: {"intro": ms, "still": ms, "duration": ms, "opening": file,
                                 "v": content hash, added to the URL as ?v=}}}

Some live wallpapers follow the system's dark theme, and their still previews show the light look.
Recordings of those made in dark mode go in NIGHT_DIR, under the same names. Each becomes
OUT/<previewRes>_night.mp4, resting on the same moment as the day clip, plus a night shot of that
frame (previews/{thumb,full}/<previewRes>_night.webp) for the poster, and a "night" entry in the
wallpaper's clip: {"file": ..., "intro": ms, "still": ms, "duration": ms}.

Usage: python3 docs/tools/make_motion_clips.py RAW_DIR OUT_DIR [NIGHT_DIR]
"""
import hashlib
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
# A freshly loaded engine stalls now and then during its start animation (textures still uploading).
# The animation advances per drawn frame, so a stall only freezes it: during the intro, gaps between
# recorded frames are closed down to this, which plays the animation through smoothly.
MAX_INTRO_GAP = 1 / 30
# Blank frames this early into a recording are the gap between the picker's two engines.
BLANK_WINDOW = 4.5
# A jump this big (mean grey difference between consecutive 60 fps frames) after nothing but still
# frames, within POP_WINDOW seconds of the first one, is a picture popping in over a loading
# background.
POP_WINDOW, POP_JUMP = 0.4, 8
# Opening frames are kept at the clip's own size, so they match its first frame exactly.
OPENING_QUALITY = 85


def run(*args):
    subprocess.run(args, check=True, capture_output=True)


def band(aspect: float) -> str:
    return (f"crop=iw:ih-{UI_TOP + UI_BOTTOM}:0:{UI_TOP},"
            f"crop='if(gt(iw/ih,{aspect}),ih*{aspect},iw)':'if(gt(iw/ih,{aspect}),ih,iw/{aspect})'")


def first_drawn_frame(raw: Path, aspect: float) -> float:
    """Seconds into the recording where the recreated picker's wallpaper starts: the first frame
    with something on it after the picker's last loading spinner (a few bluish dots in the middle
    of an otherwise black display) or its last blank frame. Falls back to 1 s."""
    fps = 60
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-t", "6", "-i", str(raw), "-vf", f"{band(aspect)},fps={fps},scale=90:-2",
            f"{tmp}/%04d.png")
        last_spinner = None
        for i, f in enumerate(sorted(Path(tmp).glob("*.png"))):
            im = Image.open(f).convert("RGB")
            w, h = im.size
            inside = inside_lit = outside = outside_lit = 0
            for n, (r, g, b) in enumerate(im.getdata()):
                x, y = n % w, n // w
                if abs(x - w / 2) < w * 0.12 and abs(y - h / 2) < h * 0.07:
                    inside += 1
                    inside_lit += b > 60 and b > r + 30
                else:
                    outside += 1
                    outside_lit += max(r, g, b) > 10
            loading = inside_lit > 0 and outside_lit < outside * 0.01
            # A wallpaper that loads fast gets no spinner when the picker is recreated, only a
            # few blank frames between the old engine and the new one (well within the first
            # seconds: the recreation comes about 2.5 s in).
            blank = inside_lit == 0 and outside_lit == 0 and i < BLANK_WINDOW * fps
            if loading or blank:
                last_spinner = i
        if last_spinner is None:
            return 1.0
        # The display can stay blank for a few frames before the first one is drawn; a wallpaper
        # that fades in from black starts on its first visible frame.
        frames = sorted(Path(tmp).glob("*.png"))
        first = last_spinner + 1
        while (first < len(frames) - 1 and first - last_spinner < fps
               and max(hi for _, hi in Image.open(frames[first]).convert("RGB").getextrema()) < 8):
            first += 1
        # Some engines hold a still background first and draw their picture a few frames later: a
        # loading state, not a start animation (those move from the first frame), so start on the
        # picture.
        for i in range(first + 1, min(first + round(POP_WINDOW * fps), len(frames))):
            a, b = (Image.open(frames[j]).convert("L") for j in (i - 1, i))
            change = ImageStat.Stat(ImageChops.difference(a, b)).mean[0]
            if change > POP_JUMP:
                first = i
                break
            if change > 1:
                break
    return first / fps


def encode(raw: Path, out: Path, aspect: float, start: float):
    total = INTRO + LOOP
    # PREV_INPTS/PREV_OUTPTS: each frame follows the last one by its recorded gap, capped during
    # the intro (MAX_INTRO_GAP).
    retime = (f"setpts='if(eq(N,0),0,PREV_OUTPTS+if(lt(T,{INTRO}),"
              f"min(PTS-PREV_INPTS,{MAX_INTRO_GAP:.4f}/TB),PTS-PREV_INPTS))'")
    graph = (f"[0:v]{retime},{band(aspect)},scale={WIDTH}:-2:flags=lanczos,fps={FPS},"
             "format=yuv420p,"
             # scrcpy only writes frames that change: hold the last one for still wallpapers.
             f"tpad=stop_mode=clone:stop_duration={INTRO + LOOP},split=3[a][b][c];"
             f"[a]trim=0:{total - FADE},setpts=PTS-STARTPTS[body];"
             f"[b]trim={total - FADE}:{total},setpts=PTS-STARTPTS[tail];"
             f"[c]trim={INTRO - FADE}:{INTRO},setpts=PTS-STARTPTS[lead];"
             f"[tail][lead]xfade=transition=fade:duration={FADE}:offset=0,format=yuv420p[seam];"
             f"[body][seam]concat=n=2:v=1[v]")
    # A little more than the clip, for the intro's closed gaps.
    run("ffmpeg", "-y", "-ss", f"{start:.2f}", "-t", str(total + 2), "-i", str(raw),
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


def version(clip: Path) -> str:
    """A short hash of the clip's bytes. The app adds it to the clip's URL, so a re-recorded clip
    (same file name) never plays from the old recording's cache."""
    return hashlib.sha1(clip.read_bytes()).hexdigest()[:10]


def clip(raw: Path, out: Path, aspect: float) -> str:
    """Encodes [raw] into [out] unless that is up to date, and writes its opening frame; returns
    the opening frame's file name."""
    if not out.exists() or out.stat().st_mtime < raw.stat().st_mtime:
        # scrcpy writes nothing while the picture holds still: a still wallpaper's recording can
        # end on its first frame.
        last = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
             str(raw)], check=True, capture_output=True, text=True).stdout)
        encode(raw, out, aspect, min(first_drawn_frame(raw, aspect), max(0.0, last - 0.05)))
    opening = ASSETS / "opening" / f"{out.stem}.webp"
    opening.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-i", str(out), "-frames:v", "1", f"{tmp}/opening.png")
        Image.open(f"{tmp}/opening.png").convert("RGB").save(
            opening, "WEBP", quality=OPENING_QUALITY, method=6)
    return opening.name


def main(raw_dir: Path, out_dir: Path, night_dir: Optional[Path] = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = {}
    for raw in sorted(raw_dir.glob("*.mkv")):
        name = raw.stem
        still = Image.open(ASSETS / "thumb" / f"{name}.webp")
        aspect = still.width / still.height
        out = out_dir / f"{name}.mp4"
        opening = clip(raw, out, aspect)
        clips[name] = {
            "intro": round(INTRO * 1000),
            "still": still_frame_ms(out, still),
            "duration": round((INTRO + LOOP) * 1000),
            "opening": opening,
            "v": version(out),
        }
        print(f"{name}: still at {clips[name]['still']} ms, {out.stat().st_size // 1024} KB")
        night = night_dir and night_dir / raw.name
        if night and night.exists():
            night_out = out_dir / f"{name}_night.mp4"
            night_opening = clip(night, night_out, aspect)
            start = first_drawn_frame(night, aspect)
            write_night_shot(night, name, aspect, start + clips[name]["still"] / 1000)
            clips[name]["night"] = {**clips[name], "file": night_out.name, "opening": night_opening,
                                     "v": version(night_out)}
            print(f"{name}: night clip, {night_out.stat().st_size // 1024} KB")
    manifest = {"base": BASE_URL, "clips": clips}
    (ASSETS / "motion.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"{len(clips)} clips; manifest written")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
