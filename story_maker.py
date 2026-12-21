"""Reference-style story animation engine (Sunil Solves jaise edit ki samajh se banaya gaya):
- Dark navy/purple minimal background
- Isometric translucent city blocks, highlighted building, red pin, stick character (story scenes)
- Task bars: icon box -> label -> growing purple line -> app badge
- Recap cards row (1-5) with screenshot-worthy payoff
- Persistent 'SAWAAL x/3' game badge top-right, chapters, light music (copyright-free)
Faceless animated explainer — host/camera nahi, poora visual storytelling."""
import math
import subprocess

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"
PURPLE = (138, 92, 255)
RED = (235, 45, 70)


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _bg(t):
    img = Image.new("RGB", (W, H), (10, 10, 26))
    d = ImageDraw.Draw(img)
    for y in range(H):
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(10 + 26 * f), int(10 + 8 * f), int(26 + 44 * f)))
    for i in range(26):  # subtle dots/stars static-ish
        x = (i * 173) % W; y = (i * 97 + int(t * 6)) % H
        d.ellipse([x, y, x + 4, y + 4], fill=(120, 110, 190))
    return img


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


def _cube(d, x, y, s, tone=0):
    shades = [(88, 60, 175, 120), (70, 46, 140, 110), (104, 74, 196, 130)]
    front = shades[tone % 3]
    top = (min(255, front[0] + 45), min(255, front[1] + 40), min(255, front[2] + 40), front[3])
    side = (max(0, front[0] - 28), max(0, front[1] - 24), max(0, front[2] - 6), front[3])
    d.rectangle([x, y + s * 0.35, x + s, y + s], fill=front)
    d.polygon([(x, y + s * 0.35), (x + s * 0.22, y), (x + s * 1.22, y), (x + s, y + s * 0.35)], fill=top)
    d.polygon([(x + s, y + s * 0.35), (x + s * 1.22, y), (x + s * 1.22, y + s), (x + s, y + s)], fill=side)


def _figure(d, x, y, s, t):
    bob = int(4 * math.sin(t * 2.2))
    y += bob
    d.ellipse([x - s * 0.16, y, x + s * 0.16, y + s * 0.32], fill=(245, 245, 250))
    d.line([(x, y + s * 0.32), (x, y + s * 0.62)], fill=(245, 245, 250), width=int(s * 0.13))
    d.line([(x, y + s * 0.42), (x - s * 0.24, y + s * 0.56)], fill=(245, 245, 250), width=int(s * 0.1))
    d.line([(x, y + s * 0.42), (x + s * 0.24, y + s * 0.52)], fill=(245, 245, 250), width=int(s * 0.1))
    d.line([(x, y + s * 0.62), (x - s * 0.18, y + s * 0.92)], fill=(245, 245, 250), width=int(s * 0.11))
    d.line([(x, y + s * 0.62), (x + s * 0.18, y + s * 0.92)], fill=(245, 245, 250), width=int(s * 0.11))
    pr = int(s * (0.34 + 0.03 * math.sin(t * 3)))
    d.ellipse([x - pr, y + s * 0.9, x + pr, y + s * 1.04], outline=RED + (255,), width=6)


def _story_scene(d, t, local, scene, off):
    # background translucent blocks (seeded positions, slow pan)
    positions = [(60, 330, 190), (280, 430, 150), (150, 520, 230), (460, 360, 170), (80, 620, 150),
                 (1560, 380, 200), (1400, 560, 160), (1680, 600, 230), (1180, 660, 150), (340, 650, 180)]
    for i, (x, y, s) in enumerate(positions):
        _cube(d, x + off, y, s, i)
    # main building center-right
    bx, by, bs = 940 + off, 250, 330
    d.rectangle([bx, by + bs * 0.35, bx + bs, by + bs], fill=(196, 188, 232))
    d.polygon([(bx, by + bs * 0.35), (bx + bs * 0.22, by), (bx + bs * 1.22, by), (bx + bs, by + bs * 0.35)], fill=(226, 220, 248))
    d.polygon([(bx + bs, by + bs * 0.35), (bx + bs * 1.22, by), (bx + bs * 1.22, by + bs), (bx + bs, by + bs)], fill=(168, 158, 208))
    for r in range(3):
        for c in range(3):
            wx = bx + 42 + c * 92; wy = by + 138 + r * 60
            lit = ((r * 3 + c + int(t * 0.7)) % 5 == 0)
            d.rectangle([wx, wy, wx + 52, wy + 44], fill=(255, 214, 110) if lit else (110, 92, 210))
    # red pin bobbing above building
    pin_bob = int(10 * math.sin(t * 2.6))
    px, py = bx + bs // 2, by - 88 + pin_bob
    d.ellipse([px - 44, py, px + 44, py + 88], fill=RED)
    d.polygon([(px - 30, py + 66), (px + 30, py + 66), (px, py + 150)], fill=RED)
    d.ellipse([px - 17, py + 26, px + 17, py + 60], fill=(14, 10, 26))
    # character bottom-left of building
    _figure(d, bx - 90, by + bs + 30, 190, t)
    # action label chip pop
    label = scene.get("label", "")
    if label and local > 0.18:
        pop = 1.0 + 0.25 * math.exp(-(local - 0.18) * 9)
        lf = _font(int(46 * pop))
        tw = d.textlength(label.upper(), font=lf)
        cxp, cyp = bx + bs + 250, by + 300
        d.rounded_rectangle([cxp - tw / 2 - 34, cyp - 38, cxp + tw / 2 + 34, cyp + 38], radius=20, fill=RED)
        d.text((cxp - tw / 2, cyp - 27), label.upper(), font=lf, fill=(255, 255, 255))


def _tasks_scene(d, t, local, scene):
    y = 300
    for i, task in enumerate(scene.get("tasks", [])[:3]):
        if local < i * 0.22:
            continue
        icon, label, badge = (list(task) + ["", "", "M"])[:3] if isinstance(task, (list, tuple)) else (str(task)[:2].upper(), str(task), "M")
        prog = min(1.0, max(0.0, (local - i * 0.22) / 0.3))
        # left icon box (monogram)
        d.rounded_rectangle([110, y - 6, 246, y + 130], radius=22, fill=(52, 40, 110), outline=PURPLE + (255,), width=3)
        itf = _font(44)
        itw = d.textlength(str(icon).upper(), font=itf)
        d.text((178 - itw / 2, y + 40), str(icon).upper(), font=itf, fill=(255, 255, 255))
        # label center
        lf = _font(46)
        ltw = d.textlength(str(label).upper(), font=lf)
        d.text(((W - ltw) / 2, y + 36), str(label).upper(), font=lf, fill=(255, 255, 255))
        # growing purple line to badge
        x1, x2 = 560, int(560 + 1080 * prog)
        d.line([(x1, y + 64), (x2, y + 64)], fill=PURPLE + (255,), width=10)
        # badge circle right
        bx2, by2 = 1720, y + 62
        d.ellipse([bx2 - 52, by2 - 52, bx2 + 52, by2 + 52], fill=(240, 240, 248), outline=PURPLE + (255,), width=4)
        bf = _font(48); btw = d.textlength(str(badge), font=bf)
        d.text((bx2 - btw / 2, by2 - 30), str(badge), font=bf, fill=(90, 60, 200))
        y += 190


def _recap_scene(d, t, local, scene):
    cards = scene.get("cards", [])[:5]
    n = max(1, len(cards))
    cw, ch = 330, 430
    total_w = n * cw + (n - 1) * 28
    x0 = (W - total_w) // 2
    for i, card in enumerate(cards):
        if local < 0.04 + i * 0.07:
            continue
        icon, label = (list(card) + ["", ""])[:2] if isinstance(card, (list, tuple)) else ("?", str(card))
        x = x0 + i * (cw + 28); y = 320
        last = (i == n - 1)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=28,
                            fill=(225, 40, 60) if last else (86, 58, 180), outline=(200, 180, 255), width=3)
        d.text((x + 34, y + 26), str(i + 1), font=_font(58), fill=(255, 255, 255))
        # icon circle center
        cx, cy = x + cw // 2, y + 185
        d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(255, 255, 255))
        icf = _font(52); itw = d.textlength(str(icon).upper(), font=icf)
        d.text((cx - itw / 2, cy - 30), str(icon).upper(), font=icf, fill=(86, 58, 180) if not last else (225, 40, 60))
        # label bottom wrapped
        ly = y + ch - 118
        for line in _wrap(d, str(label).upper(), _font(32), cw - 44)[:3]:
            ltw = d.textlength(line, font=_font(32))
            d.text((x + (cw - ltw) / 2, ly), line, font=_font(32), fill=(255, 255, 255)); ly += 40


def make_story_video(wav_path, scenes, scene_durations, title, out_path, total_duration):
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
            img = _bg(t)
            d = ImageDraw.Draw(img, "RGBA")
            off = int(14 * math.sin(t * 0.3))  # slow camera pan
            visual = scene.get("visual", "story")
            # heading top-left (recap heading bada)
            hf = _font(62 if visual == "recap" else 50)
            hy = 66
            for line in _wrap(d, scene["heading"], hf, 1250)[:2]:
                d.text((64, hy), line, font=hf, fill=(255, 255, 255)); hy += int(hf.size * 1.15)
            if visual == "story":
                _story_scene(d, t, local, scene, off)
            elif visual == "tasks":
                _tasks_scene(d, t, local, scene)
            elif visual == "recap":
                _recap_scene(d, t, local, scene)
            else:
                _story_scene(d, t, local, scene, off)
            # persistent SAWAAL badge top-right
            if badge:
                bf = _font(36); btw = d.textlength(badge, font=bf)
                d.rounded_rectangle([W - btw - 92, 48, W - 36, 112], radius=16, fill=(16, 14, 40), outline=PURPLE + (255,), width=3)
                d.text((W - btw - 64, 62), badge, font=bf, fill=(255, 255, 255))
            # caption bottom (clean, small)
            cur = next((c for s, e, c in all_chunks if s <= t < e), all_chunks[-1][2])
            cf = _font(36); twd = d.textlength(cur, font=cf)
            d.rounded_rectangle([(W - twd) / 2 - 22, 962, (W + twd) / 2 + 22, 1014], radius=12, fill=(0, 0, 0, 130))
            d.text(((W - twd) / 2, 970), cur, font=cf, fill=(255, 255, 255))
            p = min(1.0, t / total_duration) if total_duration else 1.0
            d.rounded_rectangle([64, H - 26, W - 64, H - 16], radius=5, fill=(255, 255, 255, 45))
            d.rounded_rectangle([64, H - 26, 64 + (W - 128) * p, H - 16], radius=5, fill=PURPLE + (255,))
            writer.append_data(np.asarray(img))
    finally:
        writer.close()

    # halka copyright-free music (reference jaisa soft background)
    import motion_maker
    music_path = out_path.replace(".mp4", "_music.wav")
    motion_maker.make_music(total_duration, music_path)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path, "-i", music_path,
                    "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.07[mus];[voice][mus]amix=inputs=2:duration=first[aout]",
                    "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", out_path], check=True, capture_output=True, text=True)
    return out_path


def make_thumbnail_v3(title, button_text, out_path):
    """Reference jaisa thumbnail: left bada text (white + yellow box), right bada laal button + robot."""
    tw_, th_ = 1280, 720
    img = Image.new("RGB", (tw_, th_), (12, 10, 30))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(th_):
        f = y / th_
        d.line([(0, y), (tw_, y)], fill=(int(12 + 30 * f), int(10 + 6 * f), int(30 + 55 * f)))
    for i in range(16):  # circuit dots
        x, y = (i * 211) % tw_, (i * 137) % th_
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(120, 100, 220))
        d.line([(x, y), (x + 70, y)], fill=(120, 100, 220, 120), width=3)
    words = title.replace("|", " ").split()
    line1 = " ".join(words[:2]).upper()
    rest = " ".join(words[2:]).upper() or "MAT DABAO!"
    d.text((56, 120), line1, font=_font(118), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    bsize = 104
    bf = _font(bsize)
    while d.textlength(rest, font=bf) > 780 and bsize > 44:
        bsize -= 8; bf = _font(bsize)
    btw = d.textlength(rest, font=bf)
    d.rounded_rectangle([44, 262, 44 + btw + 56, 262 + 150], radius=26, fill=(255, 210, 0))
    d.text((72, 284), rest, font=bf, fill=(12, 10, 26))
    d.text((58, 458), "5 SWITCH ABHI BADLO", font=_font(46), fill=(255, 255, 255))
    # robot head above button (simple shapes)
    rx, ry = 930, 90
    d.rounded_rectangle([rx, ry, rx + 250, ry + 190], radius=42, fill=(238, 240, 250), outline=(90, 60, 200), width=6)
    for ex in (rx + 58, rx + 142):
        d.ellipse([ex, ry + 62, ex + 52, ry + 114], fill=(45, 120, 255))
    d.line([(rx + 50, ry + 150), (rx + 200, ry + 150)], fill=(45, 45, 60), width=9)
    d.line([(rx + 125, ry), (rx + 125, ry - 42)], fill=(238, 240, 250), width=9)
    d.ellipse([rx + 108, ry - 62, rx + 142, ry - 28], fill=(255, 60, 60))
    # big red button bottom-right (rotated layer)
    btn = Image.new("RGBA", (560, 300), (0, 0, 0, 0))
    bd = ImageDraw.Draw(btn)
    bd.rounded_rectangle([8, 58, 552, 252], radius=44, fill=(228, 32, 52))
    bd.rounded_rectangle([8, 58, 552, 150], radius=44, fill=(255, 90, 105))
    bf2 = _font(56)
    lines = button_text.upper().split("\n")
    yy = 84
    for ln in lines:
        lw = bd.textlength(ln, font=bf2)
        bd.text(((560 - lw) / 2, yy), ln, font=bf2, fill=(255, 255, 255)); yy += 68
    btn = btn.rotate(-7, expand=True, resample=Image.BILINEAR)
    img.paste(btn, (640, 380), btn)
    img.save(out_path, quality=92)
    return out_path
