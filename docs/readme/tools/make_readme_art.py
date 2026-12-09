"""Build README art: logo SVGs, fanned hero banners, a screenshot strip and framed clips."""
import os, subprocess, sys, tempfile, glob
from PIL import Image, ImageDraw, ImageFilter

HI = "/Users/marcos/dev/wallman-apks/screenshots/expressive/hires"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

# ---------- logo ----------
PAL = {
    "light": dict(bg="#DFE0FF", back="#E9B9D3", front="#3B4BC2", sun="#FFFFFF", hill="#9AA6FF"),
    "dark": dict(bg="#1A2263", back="#D9A4C2", front="#BBC3FF", sun="#1A2263", hill="#6573E0"),
}
for name, c in PAL.items():
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 18 72 72" width="160" height="160">
  <rect x="18" y="18" width="72" height="72" rx="22" fill="{c['bg']}"/>
  <g transform="translate(1.5 0) translate(54 54) scale(0.92) translate(-54 -54)">
    <path transform="rotate(-12 45 54)" fill="{c['back']}" d="M41,31H49A10,10 0,0 1,59 41V67A10,10 0,0 1,49 77H41A10,10 0,0 1,31 67V41A10,10 0,0 1,41 31Z"/>
    <g transform="rotate(8 58 54)">
      <path fill="{c['front']}" d="M54,28H62A11,11 0,0 1,73 39V69A11,11 0,0 1,62 80H54A11,11 0,0 1,43 69V39A11,11 0,0 1,54 28Z"/>
      <path fill="{c['hill']}" d="M43,66C51,58 60,71 73,60V69A11,11 0,0 1,62 80H54A11,11 0,0 1,43 69Z"/>
      <path fill="{c['sun']}" d="M58,41A5.5,5.5 0,1 0,69 41A5.5,5.5 0,1 0,58 41Z"/>
    </g>
  </g>
</svg>
'''
    open(f"{OUT}/logo-{name}.svg", "w").write(svg)


# ---------- phone frame ----------
def phone(img, width, bezel_col=(24, 24, 28, 255)):
    """Screenshot inside a slim rounded phone body, RGBA, transparent outside."""
    img = img.convert("RGB")
    h = round(img.height * width / img.width)
    scr = img.resize((width, h), Image.LANCZOS)
    b = max(4, round(width * 0.028))
    r = round(width * 0.1)
    W, H = width + 2 * b, h + 2 * b
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, W - 1, H - 1), r + b, fill=bezel_col)
    mask = Image.new("L", scr.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, h - 1), r, fill=255)
    body.paste(scr, (b, b), mask)
    return body


def shadowed(layer, blur, alpha, dy):
    pad = blur * 3
    out = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad + dy), (0, 0, 0, 0))
    a = layer.getchannel("A").point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 255))
    sh.putalpha(a)
    tmp = Image.new("RGBA", out.size, (0, 0, 0, 0))
    tmp.paste(sh, (pad, pad + dy))
    out = Image.alpha_composite(out, tmp.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(layer, (pad, pad))
    return out


def place(canvas, layer, cx, cy, angle=0):
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(layer, (round(cx - layer.width / 2), round(cy - layer.height / 2)))


def still(n):
    return Image.open(f"{HI}/stills/{n}.png")


def save_webp(im, path, q=86):
    im.save(path, "WEBP", quality=q, method=6)
    print(path, os.path.getsize(path) // 1024, "KB", im.size)


# ---------- hero: three screens fanned like the icon ----------
for theme in ("light", "dark"):
    S = 2  # supersample
    W, H = 1600 * S, 940 * S
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pw = 360 * S
    blur, al = 26 * S, 110 if theme == "light" else 200
    left = shadowed(phone(still(f"05-categories-{theme}"), pw), blur, al, 14 * S)
    right = shadowed(phone(still(f"04-details-{theme}"), pw), blur, al, 14 * S)
    centre = shadowed(phone(still(f"02-explore-recoloured-{theme}"), round(pw * 1.08)), blur, al, 18 * S)
    place(cv, left, W / 2 - 400 * S, H / 2 + 34 * S, 9)
    place(cv, right, W / 2 + 400 * S, H / 2 + 34 * S, -9)
    place(cv, centre, W / 2, H / 2, 0)
    cv = cv.resize((W // S, H // S), Image.LANCZOS)
    save_webp(cv, f"{OUT}/hero-{theme}.webp", 88)

# ---------- strip: five screens, light and dark alternating ----------
S = 2
names = ["03-grid-light", "06-category-details-dark", "04b-details-actions-light", "07-more-dark", "08-about-light"]
pw, gap = 300 * S, 34 * S
frames = [shadowed(phone(still(n), pw), 16 * S, 120, 8 * S) for n in names]
fw, fh = frames[0].size
step = pw + gap + 2 * round(pw * 0.028)
W = step * (len(frames) - 1) + fw
cv = Image.new("RGBA", (W, fh), (0, 0, 0, 0))
for i, f in enumerate(frames):
    cv.alpha_composite(f, (i * step, 0))
cv = cv.resize((W // S, fh // S), Image.LANCZOS)
save_webp(cv, f"{OUT}/screens.webp", 86)

# ---------- clips: framed animated webp ----------
CLIPS = [("carousel-recolour-light", "clip-recolour"), ("open-category-dark", "clip-category"),
         ("open-wallpaper-details-light", "clip-details")]
for src, dst in CLIPS:
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{HI}/clips/{src}.mp4",
                        "-vf", "fps=24,scale=720:-2:flags=lanczos", f"{td}/f%04d.png"], check=True)
        fr = []
        for p in sorted(glob.glob(f"{td}/f*.png")):
            ph = phone(Image.open(p), 360)
            fr.append(ph)
        dur = [1000 // 24] * len(fr)
        dur[0], dur[-1] = 700, 1300  # rest on the first and last frame before looping
        fr[0].save(f"{OUT}/{dst}.webp", "WEBP", save_all=True, append_images=fr[1:], duration=dur,
                   loop=0, quality=70, method=4)
        print(dst, os.path.getsize(f"{OUT}/{dst}.webp") // 1024, "KB", len(fr), "frames", fr[0].size)
