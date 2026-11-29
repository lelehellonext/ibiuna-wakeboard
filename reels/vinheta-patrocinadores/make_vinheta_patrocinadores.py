import os, shutil, subprocess
from PIL import Image, ImageChops, ImageDraw, ImageFont

SITE = "/Users/leandropereirapinto/Documents/export/Code/Site/w&s/ibiuna-wakesurf/public/img"
OUT_DIR = "/Users/leandropereirapinto/Documents/export/Code/Site/Wake&Surf2026/reels"
OUT = f"{OUT_DIR}/vinheta-patrocinadores-1080x1920.mp4"
MUSIC = f"{OUT_DIR}/mixkit-surfs-up-dude.mp3"
TMP = "/tmp/vinheta"
FONT = "/System/Library/Fonts/Supplemental/Futura.ttc"
W, H, FPS = 1080, 1920, 30

INK = (20, 20, 20)
GOLD = (190, 138, 52)
MUTED = (120, 120, 120)
WHITE = (255, 255, 255)

T_BG = 3.0
T_LOGOS = 5.0
FADE = 0.4
TOTAL = T_BG + T_LOGOS

MASTER = "btg-wm.png"
APOIO = [
    "vissla.png",
    "clsolar.png",
    "corona.png",
    "yh-brasil.png",
    "hellonext.png",
    "iwc-logo.png",
    "nautique.png",
]


def font(size, index=2):
    return ImageFont.truetype(FONT, size, index=index)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def trim(im):
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, WHITE)
    diff = ImageChops.difference(rgb, bg).convert("L").point(lambda v: 255 if v > 18 else 0)
    box = diff.getbbox()
    return im.crop(box) if box else im


def load_logo(name, max_w, max_h):
    im = trim(Image.open(f"{SITE}/apoiadores/{name}").convert("RGBA"))
    s = min(max_w / im.width, max_h / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def paste_alpha(base, im, xy, alpha):
    if alpha <= 0:
        return
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(xy[0]), int(xy[1])))


def text_center(img, s, f, y, fill, alpha=1.0, spacing=0):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    widths = [d.textlength(c, font=f) for c in s]
    x = (W - (sum(widths) + spacing * (len(s) - 1))) / 2
    for c, cw in zip(s, widths):
        d.text((x, y), c, font=f, fill=fill + (int(255 * alpha),))
        x += cw + spacing
    img.alpha_composite(layer)


capa = Image.open(f"{SITE}/capa.jpg").convert("RGB")
CW, CH = capa.size
crop_w = int(CH * W / H)

master = load_logo(MASTER, 740, 300)
apoio = [load_logo(n, 360, 250 if n == "iwc-logo.png" else 170) for n in APOIO]


def frame_bg(t):
    hold = 1.0
    x_end = CW - crop_w - 60
    if t < hold:
        x, zoom = 0, 1.0 + 0.04 * (t / hold)
    else:
        p = ease((t - hold) / (T_BG - hold))
        x, zoom = x_end * p, 1.04 - 0.04 * p
    cw, ch = crop_w / zoom, CH / zoom
    cx, cy = x + (crop_w - cw) / 2, (CH - ch) / 2
    return capa.resize((W, H), Image.LANCZOS, box=(cx, cy, cx + cw, cy + ch)).convert("RGBA")


GRID_TOP = 820
ROW_H = 245
COLS = [W * 0.27, W * 0.73]


def frame_logos(t):
    img = Image.new("RGBA", (W, H), WHITE + (255,))

    a = ease_out((t - 0.05) / 0.45)
    text_center(img, "PATROCINADOR MASTER", font(38), 250 + (1 - a) * 20, GOLD, a, spacing=6)
    s = 0.92 + 0.08 * ease_out((t - 0.05) / 0.6)
    m = master.resize((int(master.width * s), int(master.height * s)), Image.LANCZOS)
    paste_alpha(img, m, ((W - m.width) / 2, 330 + (300 - m.height) / 2 + (1 - a) * 30), a)

    d = ImageDraw.Draw(img)
    dv = ease_out((t - 0.7) / 0.4)
    if dv > 0:
        half = int(80 * dv)
        d.rounded_rectangle([W // 2 - half, 690, W // 2 + half, 696], radius=3, fill=GOLD)

    b = ease_out((t - 0.85) / 0.4)
    text_center(img, "APOIO", font(34), 730 + (1 - b) * 15, MUTED, b, spacing=8)

    for i, lg in enumerate(apoio):
        row, col = divmod(i, 2)
        cx = W / 2 if i == len(apoio) - 1 and len(apoio) % 2 else COLS[col]
        cy = GRID_TOP + row * ROW_H + ROW_H / 2
        k = ease_out((t - (1.05 + i * 0.16)) / 0.4)
        paste_alpha(img, lg, (cx - lg.width / 2, cy - lg.height / 2 + (1 - k) * 35), k)

    return img


def render():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP)
    n = int(round(TOTAL * FPS))
    for i in range(n):
        t = i / FPS
        if t < T_BG:
            img = frame_bg(t)
            if t > T_BG - FADE:
                white = Image.new("RGBA", (W, H), WHITE + (255,))
                img = Image.blend(img, white, ease((t - (T_BG - FADE)) / FADE))
        else:
            img = frame_logos(t - T_BG)
        img.convert("RGB").save(f"{TMP}/{i:04d}.jpg", quality=94)

    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-framerate", str(FPS), "-i", f"{TMP}/%04d.jpg",
        "-i", MUSIC,
        "-filter_complex", f"[1:a]atrim=0:{TOTAL},afade=t=in:d=0.3,afade=t=out:st={TOTAL - 0.8}:d=0.8[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        OUT,
    ], check=True)
    print(OUT)


if __name__ == "__main__":
    render()
