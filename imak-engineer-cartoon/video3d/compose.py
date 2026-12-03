#!/usr/bin/env python3
"""Edit the 3D film: render/shot1..5 (720x900 PNG, 24 fps) -> 1080x1350 with captions, short cross-cuts, an i.Mak end card
and render/soundtrack.wav (soundtrack.py) -> the-3am-call-3d-4x5.mp4
Usage: python3 compose.py"""
import glob
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "render")
W, H, FPS = 1080, 1350, 24
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FBOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
font = lambda p, s: ImageFont.truetype(p if os.path.exists(p) else FBOLD, s)
LOGO = os.path.join(HERE, "..", "video", "img", "imak-logo-white.png")
SHOTS = [1, 2, 3, 4, 5]
END = 3.5

# captions: (shot, t0, t1, kicker, text)  times are seconds inside the shot
CAPS = [
    (1, 0.3, 4.9, None, "3:07 AM"),
    (1, 2.5, 4.9, "Incoming call", "“Mixer line 2 is down. AGAIN.”"),
    (2, 0.8, 4.9, None, "Third gearbox this year."),
    (3, 1.4, 3.5, "Investigating", "Shock loads. Wrong service factor. Cheap coupling."),
    (3, 3.8, 5.4, "Verdict", "The gearbox wasn't the problem. The selection was."),
    (4, 3.3, 5.9, "The fix", "Right load. Right coupling. Right drive."),
    (5, 1.0, 4.9, "6 months later", "Nobody calls at 3 a.m."),
]


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def caption(im, shot, t):
    d = ImageDraw.Draw(im, "RGBA")
    for s, a, b, kick, text in CAPS:
        if s != shot or not (a <= t <= b):
            continue
        k = min(1, (t - a) / 0.3, (b - t) / 0.25)
        dy = int((1 - min(1, (t - a) / 0.35)) * 40)
        alpha = int(255 * max(0, k))
        if text == "3:07 AM":
            f = font(FB, 120)
            d.text((70, 80 + dy), text, font=f, fill=(255, 255, 255, alpha), stroke_width=3, stroke_fill=(10, 20, 50, alpha))
            continue
        f = font(FB, 66)
        lines = wrap(d, text, f, W - 140)
        y = H - 110 - len(lines) * 76 + dy
        # soft dark band behind the text
        band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(band)
        bd.rectangle((0, y - (90 if kick else 40), W, H), fill=(8, 10, 16, int(150 * max(0, k))))
        band = band.filter(ImageFilter.GaussianBlur(40))
        im.alpha_composite(band)
        d = ImageDraw.Draw(im, "RGBA")
        if kick:
            kf = font(FBOLD, 28)
            kw = d.textlength(kick.upper(), font=kf) + 36
            d.rounded_rectangle((70, y - 70, 70 + kw, y - 20), 6, fill=(208, 2, 27, alpha))
            d.text((88, y - 64), kick.upper(), font=kf, fill=(255, 255, 255, alpha))
        for i, ln in enumerate(lines):
            d.text((70, y + i * 76), ln, font=f, fill=(255, 255, 255, alpha), stroke_width=2, stroke_fill=(0, 0, 0, int(alpha * 0.6)))


def end_card(t):
    im = Image.new("RGBA", (W, H), (13, 15, 20, 255))
    d = ImageDraw.Draw(im, "RGBA")
    for r in range(700, 0, -20):
        c = int(13 + 14 * (1 - r / 700))
        d.ellipse((W / 2 - r, 520 - r, W / 2 + r, 520 + r), fill=(c, c + 2, c + 8, 255))
    logo = Image.open(LOGO).convert("RGBA")
    lw = 520
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, ((W - lw) // 2, 330))
    k = min(1, max(0, (t - 0.4) / 0.5))
    d.rounded_rectangle((W / 2 - 180 * k, 560, W / 2 + 180 * k, 566), 3, fill=(208, 2, 27, 255))
    f = font(FB, 66)
    for i, ln in enumerate(["Which detail bit you", "last time?"]):
        d.text((W / 2, 640 + i * 80), ln, font=f, fill=(255, 255, 255, int(255 * k)), anchor="mt")
    d.text((W / 2, 1060), "i.MAK GEARBOXES & DRIVES  ·  WWW.IMAKREDUKTOR.COM", font=font(FBOLD, 28), fill=(138, 145, 160, 255), anchor="mt")
    return im


def main():
    out = os.path.join(R, "comp")
    os.makedirs(out, exist_ok=True)
    i = 0
    for s in SHOTS:
        frames = sorted(glob.glob(os.path.join(R, f"shot{s}", "*.png")))
        for j, fp in enumerate(frames):
            im = Image.open(fp).convert("RGBA").resize((W, H), Image.LANCZOS)
            caption(im, s, j / FPS)
            # 4-frame dip to black between shots
            edge = min(j, len(frames) - 1 - j)
            if edge < 3 and not (s == 1 and j < 3):
                im = Image.blend(im, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (3 - edge) / 4)
            im.convert("RGB").save(os.path.join(out, f"{i:04d}.jpg"), quality=93)
            i += 1
    main_frames = i
    for j in range(int(END * FPS)):
        im = end_card(j / FPS)
        if j < 6:
            im = Image.blend(im, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (6 - j) / 6)
        im.convert("RGB").save(os.path.join(out, f"{i:04d}.jpg"), quality=93)
        i += 1
    total = i / FPS
    dst = os.path.join(HERE, "the-3am-call-3d-4x5.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.jpg"),
                    "-i", os.path.join(R, "soundtrack.wav"), "-map", "0:v", "-map", "1:a", "-vf", "unsharp=5:5:0.35",
                    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{total:.3f}", "-movflags", "+faststart", dst], check=True)
    print("->", dst, main_frames, "frames +", END, "s end card =", round(total, 2), "s")


if __name__ == "__main__":
    main()
