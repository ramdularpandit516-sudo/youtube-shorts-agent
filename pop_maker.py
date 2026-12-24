"""Aaj ka BILLKUL ALAG style engine: Comic Pop-Art + Side-Scroller Game Animation.
Kal wale dark cinematic se pura ulta — bright colors, halftone dots, starburst words,
bhagta hua game character (legs swing + jump), coins, VS split, animated stat bars.
Roz alag theme ke liye makers rotate hote hain (cinematic / pop / story)."""
import math
import subprocess

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

PALETTES = [
    ((0, 183, 235), (0, 110, 220)),    # sky blue
    ((255, 110, 0), (230, 40, 90)),    # orange-pink
    ((30, 200, 120), (0, 150, 110)),   # green
    ((150, 60, 230), (80, 30, 190)),   # purple bright
]


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _wrap(d, text, font, max_w):
    lines, cur = [], ""
    for w in str(text).split():
        trial = f"{cur} {w}".strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def _bg(si, t):
    top, bot = PALETTES[si % len(PALETTES)]
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(top[0] + (bot[0] - top[0]) * f),
                                        int(top[1] + (bot[1] - top[1]) * f),
                                        int(top[2] + (bot[2] - top[2]) * f)))
    # halftone dots scrolling
    off = int(t * 18) % 46
    for gx in range(-46, W, 46):
        for gy in range(-46, H, 46):
            d.ellipse([gx + off, gy + 10, gx + off + 9, gy + 19], fill=(255, 255, 255))
    return img


def _stroke_text(d, xy, text, font, fill=(255, 255, 255), stroke=(0, 0, 0)):
    d.text(xy, text, font=font, fill=fill, stroke_width=7, stroke_fill=stroke)


def _gamer(d, x, y, s, t, jump=False):
    """Side-scroller character: pair swing, haath swing, chhalang."""
    jy = -abs(math.sin(t * 2.2)) * (120 if jump else 14)
    y = y + jy
    swing = math.sin(t * 9.0)
    # legs (jeans)
    d.line([(x, y + s * 0.55), (x + int(s * 0.34 * swing), y + s * 0.98)], fill=(30, 40, 90), width=int(s * 0.16))
    d.line([(x, y + s * 0.55), (x - int(s * 0.34 * swing), y + s * 0.98)], fill=(45, 60, 130), width=int(s * 0.16))
    # shoes
    d.ellipse([x + int(s * 0.26 * swing) - 16, y + s * 0.94, x + int(s * 0.26 * swing) + 30, y + s * 1.04], fill=(240, 40, 60))
    d.ellipse([x - int(s * 0.26 * swing) - 16, y + s * 0.94, x - int(s * 0.26 * swing) + 30, y + s * 1.04], fill=(240, 40, 60))
    # hoodie body
    d.rounded_rectangle([x - s * 0.24, y + s * 0.30, x + s * 0.24, y + s * 0.60], radius=26, fill=(240, 50, 140), outline=(0, 0, 0), width=6)
    # arms swing
    d.line([(x - s * 0.2, y + s * 0.38), (x - int(s * 0.34 * swing) - 8, y + s * 0.58)], fill=(240, 50, 140), width=int(s * 0.13))
    d.line([(x + s * 0.2, y + s * 0.38), (x + int(s * 0.34 * swing) + 8, y + s * 0.58)], fill=(240, 50, 140), width=int(s * 0.13))
    # head + cap backwards + headset
    d.ellipse([x - s * 0.20, y, x + s * 0.20, y + s * 0.40], fill=(255, 205, 160), outline=(0, 0, 0), width=6)
    d.pieslice([x - s * 0.22, y - s * 0.06, x + s * 0.22, y + s * 0.30], start=180, end=360, fill=(230, 30, 50))
    d.line([(x - s * 0.22, y + s * 0.12), (x - s * 0.42, y + s * 0.16)], fill=(230, 30, 50), width=int(s * 0.09))
    d.arc([x - s * 0.26, y - s * 0.04, x + s * 0.26, y + s * 0.42], start=180, end=360, fill=(20, 20, 30), width=10)
    d.ellipse([x + s * 0.03, y + s * 0.16, x + s * 0.09, y + s * 0.22], fill=(15, 15, 20))
    d.line([(x + s * 0.02, y + s * 0.30), (x + s * 0.14, y + s * 0.30)], fill=(15, 15, 20), width=6)


def _run_scene(d, t, local, scene):
    # far buildings scrolling
    for i in range(9):
        bx = int((i * 270 - t * 55) % (W + 270) - 200)
        bh = 260 + (i % 3) * 90
        d.rectangle([bx, 760 - bh, bx + 200, 760], fill=(70, 80, 150))
        for wy in range(760 - bh + 24, 740, 52):
            for wx in range(bx + 22, bx + 180, 56):
                if (wx // 56 + wy // 52) % 3 == 0:
                    d.rectangle([wx, wy, wx + 30, wy + 34], fill=(255, 230, 120))
    # sun
    d.ellipse([1640, 70, 1780, 210], fill=(255, 210, 40), outline=(0, 0, 0), width=6)
    # ground platform scrolling tiles
    d.rectangle([0, 880, W, H], fill=(240, 170, 30), outline=(0, 0, 0), width=6)
    off = int(t * 160) % 120
    for gx in range(-120, W, 120):
        d.line([(gx + off, 880), (gx + off, H)], fill=(0, 0, 0), width=5)
    d.rectangle([0, 864, W, 892], fill=(60, 200, 90), outline=(0, 0, 0), width=5)
    # coins moving left, collect sparkle near player
    for i in range(5):
        cx = int((1500 - i * 330 - t * 190) % (W + 300) - 100)
        cy = 700 - (i % 2) * 110 + int(12 * math.sin(t * 4 + i))
        cw2 = max(10, int(34 * abs(math.cos(t * 5 + i))))
        d.ellipse([cx - cw2, cy - 34, cx + cw2, cy + 34], fill=(255, 200, 30), outline=(0, 0, 0), width=5)
        d.text((cx - 9, cy - 18), "₹", font=_font(36), fill=(120, 70, 0))
    # obstacle cone jump timing
    jump = (local % 0.33) < 0.16
    _gamer(d, 430, 600, 230, t, jump=jump)
    if jump:
        d.polygon([(760, 880), (800, 800), (840, 880)], fill=(255, 90, 0), outline=(0, 0, 0))
        d.rectangle([776, 828, 824, 876], fill=(255, 255, 255))
    label = scene.get("label", "")
    if label and local > 0.15:
        pop = 1.0 + 0.3 * math.exp(-(local - 0.15) * 8)
        lf = _font(int(54 * pop)); tw = d.textlength(label.upper(), font=lf)
        cxp, cyp = 1230, 300
        d.rounded_rectangle([cxp - tw / 2 - 36, cyp - 46, cxp + tw / 2 + 36, cyp + 46], radius=24, fill=(255, 210, 0), outline=(0, 0, 0), width=7)
        d.text((cxp - tw / 2, cyp - 34), label.upper(), font=lf, fill=(10, 10, 10))


def _burst_scene(d, t, local, scene):
    cx, cy = W // 2, 560
    pts = []
    rot = t * 0.35
    for i in range(28):
        ang = rot + i * math.pi / 14
        rr = 560 if i % 2 == 0 else 410
        pts.append((cx + int(rr * math.cos(ang)), cy + int(rr * 0.62 * math.sin(ang))))
    pop = 1.0 + 0.18 * math.exp(-local * 6)
    d.polygon([(cx + int((x - cx) * pop), cy + int((y - cy) * pop)) for x, y in pts], fill=(255, 210, 0), outline=(0, 0, 0))
    label = scene.get("label", "SECRET!")
    lf = _font(96)
    ly = cy - 90 * pop
    for line in _wrap(d, label.upper(), lf, 760)[:3]:
        tw = d.textlength(line, font=lf)
        d.text((cx - tw / 2, ly), line, font=lf, fill=(200, 20, 40), stroke_width=4, stroke_fill=(0, 0, 0))
        ly += 112


def _vs_scene(d, t, local, scene):
    comp = scene.get("compare", ["GALAT SETTING", "PRO SETTING"])
    slide = min(1.0, local * 3)
    lw = int(W / 2 * slide)
    d.rectangle([0, 140, lw, 900], fill=(225, 40, 60))
    d.rectangle([W - lw, 140, W, 900], fill=(20, 190, 100))
    if local > 0.25:
        lf = _font(58)
        for line in _wrap(d, str(comp[0]).upper(), lf, 700)[:3]:
            tw = d.textlength(line, font=lf); d.text(((W / 2 - tw) / 2, 330), line, font=lf, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        for line in _wrap(d, str(comp[1] if len(comp) > 1 else "").upper(), lf, 700)[:3]:
            tw = d.textlength(line, font=lf); d.text((W / 2 + (W / 2 - tw) / 2, 330), line, font=lf, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        # X and check
        d.line([(300, 560), (370, 630)], fill=(255, 255, 255), width=18); d.line([(370, 560), (300, 630)], fill=(255, 255, 255), width=18)
        d.line([(1420, 600), (1500, 680)], fill=(255, 255, 255), width=18); d.line([(1500, 680), (1620, 530)], fill=(255, 255, 255), width=18)
    pop = 1.0 + 0.3 * math.exp(-max(0, local - 0.2) * 8)
    rr = int(105 * pop)
    d.ellipse([W // 2 - rr, 520 - rr, W // 2 + rr, 520 + rr], fill=(255, 210, 0), outline=(0, 0, 0), width=8)
    vf = _font(int(84 * pop)); tw = d.textlength("VS", font=vf)
    d.text((W / 2 - tw / 2, 520 - 48 * pop), "VS", font=vf, fill=(0, 0, 0))


def _stats_scene(d, t, local, scene):
    y = 300
    for i, bar in enumerate(scene.get("bars", [])[:4]):
        lab, pct = (list(bar) + ["", 50])[:2] if isinstance(bar, (list, tuple)) else (str(bar), 50)
        prog = min(1.0, max(0.0, (local - i * 0.18) / 0.45))
        cur = int(float(pct) * prog)
        _stroke_text(d, (90, y), str(lab).upper(), _font(44))
        d.rounded_rectangle([640, y + 6, 1560, y + 62], radius=26, fill=(255, 255, 255), outline=(0, 0, 0), width=6)
        cols = [(255, 60, 60), (255, 170, 0), (30, 200, 120), (0, 180, 255)]
        if cur > 0:
            d.rounded_rectangle([646, y + 12, 646 + int(908 * cur / 100.0), y + 56], radius=20, fill=cols[i % 4])
        _stroke_text(d, (1590, y), f"{cur}%", _font(52))
        y += 130


def _recap_scene(d, t, local, scene):
    cards = scene.get("cards", [])[:5]
    n = max(1, len(cards))
    cw, ch = 336, 440
    total_w = n * cw + (n - 1) * 26
    x0 = (W - total_w) // 2
    card_cols = [(255, 90, 40), (255, 170, 0), (30, 200, 120), (0, 170, 255), (230, 40, 80)]
    for i, card in enumerate(cards):
        if local < 0.04 + i * 0.08:
            continue
        icon, label = (list(card) + ["", ""])[:2] if isinstance(card, (list, tuple)) else ("?", str(card))
        x = x0 + i * (cw + 26); y = 330 + int(8 * math.sin(t * 2 + i))
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=30, fill=card_cols[i % 5], outline=(0, 0, 0), width=8)
        d.ellipse([x + 18, y + 18, x + 86, y + 86], fill=(255, 255, 255), outline=(0, 0, 0), width=5)
        nf = _font(44); nw = d.textlength(str(i + 1), font=nf)
        d.text((x + 52 - nw / 2, y + 30), str(i + 1), font=nf, fill=(0, 0, 0))
        d.text((x + 34, y + 120), "★", font=_font(110), fill=(255, 220, 40), stroke_width=4, stroke_fill=(0, 0, 0))
        ly = y + ch - 150
        for line in _wrap(d, str(label).upper(), _font(34), cw - 40)[:3]:
            ltw = d.textlength(line, font=_font(34))
            d.text((x + (cw - ltw) / 2, ly), line, font=_font(34), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0)); ly += 44


def make_pop_video(wav_path, scenes, scene_durations, title, out_path, total_duration):
    starts, acc = [], 0.0
    for dur in scene_durations:
        starts.append(acc); acc += dur
    all_chunks = []
    for si, scene in enumerate(scenes):
        words = scene["spoken_text"].split()
        chunks = [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)] or [scene["spoken_text"]]
        tw = sum(len(c.split()) for c in chunks); a = 0
        for c in chunks:
            nxt = a + len(c.split())
            all_chunks.append((starts[si] + scene_durations[si] * a / tw, starts[si] + scene_durations[si] * nxt / tw, c))
            a = nxt
    n_frames = max(1, int(total_duration * FPS))
    silent = out_path.replace(".mp4", "_silent.mp4")
    writer = imageio.get_writer(silent, fps=FPS, codec="libx264", quality=8,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-preset", "ultrafast"], macro_block_size=8)
    import numpy as np
    badge = ""
    try:
        for f in range(n_frames):
            t = f / FPS
            si = max(i for i, s in enumerate(starts) if s <= t)
            scene = scenes[si]
            local = (t - starts[si]) / max(0.01, scene_durations[si])
            if scene.get("badge"):
                badge = scene["badge"]
            img = _bg(si, t)
            d = ImageDraw.Draw(img, "RGBA")
            visual = scene.get("visual", "run")
            if visual not in ("run", "burst", "vs", "stats", "recap"):
                visual = {"photo": "burst", "story": "run", "tasks": "stats"}.get(visual, "run")
            if visual != "recap":
                hf = _font(54)
                hy = 54
                for line in _wrap(d, scene["heading"], hf, 1300)[:2]:
                    _stroke_text(d, (64, hy), line, hf); hy += 64
            if visual == "run":
                _run_scene(d, t, local, scene)
            elif visual == "burst":
                _burst_scene(d, t, local, scene)
            elif visual == "vs":
                _vs_scene(d, t, local, scene)
            elif visual == "stats":
                _stats_scene(d, t, local, scene)
            elif visual == "recap":
                rf = _font(64)
                _stroke_text(d, (64, 70), scene["heading"].upper(), rf)
                _recap_scene(d, t, local, scene)
            if badge:
                bf = _font(36); btw = d.textlength(badge, font=bf)
                d.rounded_rectangle([W - btw - 92, 52, W - 36, 116], radius=18, fill=(255, 210, 0), outline=(0, 0, 0), width=5)
                d.text((W - btw - 64, 66), badge, font=bf, fill=(0, 0, 0))
            cur = next((c for s, e, c in all_chunks if s <= t < e), all_chunks[-1][2])
            cf = _font(40); twd = d.textlength(cur, font=cf)
            d.text(((W - twd) / 2, 952), cur, font=cf, fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
            p = min(1.0, t / total_duration) if total_duration else 1.0
            d.rounded_rectangle([64, H - 30, W - 64, H - 18], radius=6, fill=(0, 0, 0, 70))
            d.rounded_rectangle([64, H - 30, 64 + (W - 128) * p, H - 18], radius=6, fill=(255, 60, 80))
            writer.append_data(np.asarray(img))
    finally:
        writer.close()
    import motion_maker
    music_path = out_path.replace(".mp4", "_music.wav")
    motion_maker.make_music(total_duration, music_path)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path, "-i", music_path,
                    "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.12[mus];[voice][mus]amix=inputs=2:duration=first[aout]",
                    "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", out_path], check=True, capture_output=True, text=True)
    return out_path


def make_thumbnail_pop(title, out_path):
    """CTR pop thumbnail: peela halftone bg, kaala bada text, laal burst, gamer face."""
    tw_, th_ = 1280, 720
    img = Image.new("RGB", (tw_, th_), (255, 200, 20))
    d = ImageDraw.Draw(img, "RGBA")
    for gx in range(-20, tw_, 42):
        for gy in range(-20, th_, 42):
            d.ellipse([gx, gy, gx + 13, gy + 13], fill=(255, 230, 120))
    words = title.replace("|", " ").split()
    line1 = " ".join(words[:2]).upper()
    rest = " ".join(words[2:]).upper()
    lsize = 112
    lf1 = _font(lsize)
    while d.textlength(line1, font=lf1) > 750 and lsize > 40:
        lsize -= 8; lf1 = _font(lsize)
    d.text((48, 66), line1, font=lf1, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    size = 74; rf = _font(size)
    while d.textlength(rest, font=rf) > 780 and size > 36:
        size -= 6; rf = _font(size)
    y = 210
    for line in _wrap(d, rest, rf, 760)[:3]:
        d.text((52, y), line, font=rf, fill=(10, 10, 10), stroke_width=3, stroke_fill=(255, 255, 255)); y += int(size * 1.12)
    d.text((54, y + 16), "PRO SETTING 2026", font=_font(44), fill=(200, 20, 40), stroke_width=4, stroke_fill=(255, 255, 255))
    # burst badge top-right
    cx, cy = 1060, 170
    pts = []
    for i in range(20):
        ang = i * math.pi / 10
        rr = 185 if i % 2 == 0 else 145
        pts.append((cx + int(rr * math.cos(ang)), cy + int(rr * 0.8 * math.sin(ang))))
    d.polygon(pts, fill=(235, 30, 60), outline=(0, 0, 0))
    bf = _font(48)
    for j, ln in enumerate(["99%", "HEADSHOT?"]):
        lw = d.textlength(ln, font=bf); d.text((cx - lw / 2, cy - 34 + j * 56), ln, font=bf, fill=(255, 255, 255))
    # gamer face bottom-right big circle
    fx, fy, fr = 1030, 560, 150
    d.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=(255, 205, 160), outline=(0, 0, 0), width=8)
    d.pieslice([fx - fr, fy - fr, fx + fr, fy + 10], start=180, end=360, fill=(230, 30, 50))
    d.line([(fx - fr, fy - 30), (fx - fr - 60, fy - 16)], fill=(230, 30, 50), width=18)
    d.ellipse([fx - 62, fy - 24, fx - 24, fy + 20], fill=(12, 12, 18))
    d.ellipse([fx + 26, fy - 24, fx + 64, fy + 20], fill=(12, 12, 18))
    d.arc([fx - fr, fy - fr, fx + fr, fy + fr], start=185, end=355, fill=(20, 20, 30), width=16)
    d.line([(fx - 46, fy + 72), (fx + 46, fy + 72)], fill=(12, 12, 18), width=10)
    img.save(out_path, quality=92)
    return out_path
