"""Cinematic long-video engine: letterbox film bars, film grain, Ken-Burns photo scenes,
walking-man animation (legs/arms swing, aage badhta hua), story/tasks/recap templates.
Photo scenes = badi illustrated cinematic scenes jinpe slow zoom+pan chalta hai."""
import math
import random
import subprocess

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

import story_maker as sm

W, H, FPS = 1920, 1080, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"
PURPLE = sm.PURPLE
RED = sm.RED
IW, IH = 2240, 1260  # illustration canvas (zoom-crop ke liye bada)


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _grad(img, top, bottom):
    d = ImageDraw.Draw(img)
    for y in range(img.height):
        f = y / img.height
        d.line([(0, y), (img.width, y)], fill=(int(top[0] + (bottom[0] - top[0]) * f),
                                                int(top[1] + (bottom[1] - top[1]) * f),
                                                int(top[2] + (bottom[2] - top[2]) * f)))


def _phone(d, x, y, w, h, screen, accent, label, sub):
    d.rounded_rectangle([x, y, x + w, y + h], radius=46, fill=(10, 10, 16), outline=accent, width=7)
    d.rounded_rectangle([x + 20, y + 58, x + w - 20, y + h - 20], radius=32, fill=screen)
    d.rectangle([x + w // 2 - 70, y + 18, x + w // 2 + 70, y + 44], fill=(42, 42, 56))
    if label:
        d.text((x + 44, y + 92), label, font=_font(52), fill=(255, 255, 255))
    if sub:
        d.text((x + 44, y + 164), sub, font=_font(36, False), fill=(205, 215, 235))


def _gauge(d, cx, cy, r, frac, color, label):
    # speedometer arc
    d.pieslice([cx - r, cy - r, cx + r, cy + r], start=180, end=360, fill=(38, 40, 58))
    d.pieslice([cx - r, cy - r, cx + r, cy + r], start=180, end=180 + int(180 * frac), fill=color)
    d.ellipse([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], outline=(230, 230, 240), width=5)
    ang = math.radians(180 + 180 * frac)
    d.line([(cx, cy), (cx + int((r - 30) * math.cos(ang)), cy + int((r - 30) * math.sin(ang)))], fill=(255, 255, 255), width=10)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(255, 255, 255))
    lf = _font(40); tw = d.textlength(label, font=lf)
    d.text((cx - tw / 2, cy + r + 30), label, font=lf, fill=(255, 255, 255))


def illustration(kind):
    img = Image.new("RGB", (IW, IH))
    d = ImageDraw.Draw(img, "RGBA")
    if kind == "fastphone":
        _grad(img, (8, 24, 60), (30, 90, 180))
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(14):  # speed lines
            y = 120 + i * 74
            d.line([(60, y), (620 + (i % 4) * 160, y)], fill=(0, 220, 255, 200), width=9)
        _phone(d, 980, 150, 640, 880, (16, 60, 46), (0, 255, 150), "FAST MODE", "Turant tez phone")
        _gauge(d, 640, 620, 210, 0.92, (0, 230, 130), "SPEED 92%")
        d.polygon([(1750, 220), (1620, 430), (1745, 430), (1660, 640), (1900, 380), (1768, 380)], fill=(255, 205, 40))
    elif kind == "settings":
        _grad(img, (26, 12, 52), (70, 36, 150))
        d = ImageDraw.Draw(img, "RGBA")
        _phone(d, 760, 110, 720, 980, (26, 26, 44), (190, 150, 255), "SETTINGS", "5 switch badlo")
        rows = [("Auto-start", 1), ("Cache clear", 1), ("Battery saver", 0), ("Animation scale", 1), ("RAM boost", 1)]
        y = 360
        for name, on in rows:
            d.text((820, y), name, font=_font(42), fill=(240, 240, 250))
            d.rounded_rectangle([1280, y + 2, 1400, y + 62], radius=30, fill=(0, 220, 130) if on else (90, 90, 110))
            d.ellipse([1332 if on else 1288, y + 10, 1392 if on else 1348, y + 54], fill=(255, 255, 255))
            y += 118
    else:  # slowphone (default)
        _grad(img, (48, 18, 20), (26, 26, 44))
        d = ImageDraw.Draw(img, "RGBA")
        _phone(d, 980, 150, 640, 880, (58, 26, 26), (255, 90, 90), "HANG HO RAHA", "Please wait...")
        _gauge(d, 640, 620, 210, 0.12, (255, 80, 80), "SPEED 12%")
        for cx, cy, r in [(820, 230, 90), (960, 150, 64), (700, 150, 56)]:  # smoke puffs
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 200, 215, 150))
        # loading spinner arcs
        for a in range(0, 360, 45):
            d.arc([500, 300, 640, 440], start=a, end=a + 24, fill=(255, 90, 90), width=12)
    return img


def _walking_man(d, x, y, s, t, flip=False):
    """Chalta hua aadmi: pair ulta-seedha swing, haath opposite swing, halka bounce."""
    stride = math.sin(t * 7.0)
    bob = int(6 * abs(math.sin(t * 7.0)))
    y -= bob
    d.ellipse([x - s * 0.17, y, x + s * 0.17, y + s * 0.34], fill=(248, 248, 252))          # head
    d.line([(x, y + s * 0.34), (x, y + s * 0.64)], fill=(248, 248, 252), width=int(s * 0.14))  # body
    d.line([(x, y + s * 0.44), (x + int(s * 0.26 * stride), y + s * 0.60)], fill=(248, 248, 252), width=int(s * 0.11))   # arm 1
    d.line([(x, y + s * 0.44), (x - int(s * 0.26 * stride), y + s * 0.60)], fill=(248, 248, 252), width=int(s * 0.11))   # arm 2
    d.line([(x, y + s * 0.64), (x + int(s * 0.30 * stride), y + s * 0.98)], fill=(248, 248, 252), width=int(s * 0.12))   # leg 1
    d.line([(x, y + s * 0.64), (x - int(s * 0.30 * stride), y + s * 0.98)], fill=(248, 248, 252), width=int(s * 0.12))   # leg 2
    pr = int(s * 0.36)
    d.ellipse([x - pr, y + s * 0.94, x + pr, y + s * 1.08], outline=RED + (255,), width=6)
    # motion lines peeche
    for i in range(4):
        ly = y + int(s * (0.35 + i * 0.18))
        d.line([(x - s * 0.5 - (i * 22), ly), (x - s * 0.28, ly)], fill=(0, 220, 255, 170), width=6)


def make_cinematic_video(wav_path, scenes, scene_durations, title, out_path, total_duration):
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
    illos = {k: illustration(k) for k in ("slowphone", "fastphone", "settings")}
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
            visual = scene.get("visual", "story")

            if visual == "photo":
                # Ken Burns: slow zoom + pan on illustration
                img0 = illos.get(scene.get("photo_kind", "slowphone"), illos["slowphone"])
                zoom = 1.0 + 0.14 * local
                cw_, ch_ = int(IW / zoom), int(IH / zoom)
                cx0 = int((IW - cw_) * local * 0.7); cy0 = int((IH - ch_) * (0.3 + 0.4 * local))
                img = img0.crop([cx0, cy0, cx0 + cw_, cy0 + ch_]).resize((W, H), Image.BILINEAR)
                d = ImageDraw.Draw(img, "RGBA")
                # caption heading bottom-left over dark strip
                d.rectangle([0, H - 210, W, H], fill=(0, 0, 0, 120))
                hy = H - 190
                for line in sm._wrap(d, scene["heading"], _font(56), W - 140)[:2]:
                    d.text((64, hy), line, font=_font(56), fill=(255, 255, 255)); hy += 66
            else:
                img = sm._bg(t)
                d = ImageDraw.Draw(img, "RGBA")
                hf = _font(56 if visual == "recap" else 48)
                hy = 86
                for line in sm._wrap(d, scene["heading"], hf, 1250)[:2]:
                    d.text((64, hy), line, font=hf, fill=(255, 255, 255)); hy += int(hf.size * 1.15)
                if visual == "tasks":
                    sm._tasks_scene(d, t, local, scene)
                elif visual == "recap":
                    sm._recap_scene(d, t, local, scene)
                else:
                    off = int(10 * math.sin(t * 0.3))
                    for i, (x, y, s) in enumerate([(60, 360, 190), (300, 470, 150), (1560, 400, 200), (1400, 590, 160), (340, 680, 180)]):
                        sm._cube(d, x + off, y, s, i)
                    bx, by, bs = 1020 + off, 300, 300
                    d.rectangle([bx, by + bs * 0.35, bx + bs, by + bs], fill=(196, 188, 232))
                    d.polygon([(bx, by + bs * 0.35), (bx + bs * 0.22, by), (bx + bs * 1.22, by), (bx + bs, by + bs * 0.35)], fill=(226, 220, 248))
                    d.polygon([(bx + bs, by + bs * 0.35), (bx + bs * 1.22, by), (bx + bs * 1.22, by + bs), (bx + bs, by + bs)], fill=(168, 158, 208))
                    for r in range(3):
                        for c in range(3):
                            wx = bx + 38 + c * 84; wy = by + 132 + r * 56
                            lit = ((r * 3 + c + int(t * 0.7)) % 5 == 0)
                            d.rectangle([wx, wy, wx + 48, wy + 40], fill=(255, 214, 110) if lit else (110, 92, 210))
                    pin_bob = int(10 * math.sin(t * 2.6))
                    px, py = bx + bs // 2, by - 80 + pin_bob
                    d.ellipse([px - 40, py, px + 40, py + 80], fill=RED)
                    d.polygon([(px - 27, py + 60), (px + 27, py + 60), (px, py + 138)], fill=RED)
                    d.ellipse([px - 15, py + 24, px + 15, py + 54], fill=(14, 10, 26))
                    # walking man: scene me aage badhta hai (loop pan)
                    walk_x = int(260 + (local * 620))
                    _walking_man(d, walk_x, 640, 210, t)
                    label = scene.get("label", "")
                    if label and local > 0.18:
                        pop = 1.0 + 0.25 * math.exp(-(local - 0.18) * 9)
                        lf = _font(int(46 * pop)); tw = d.textlength(label.upper(), font=lf)
                        cxp, cyp = bx + bs + 230, by + 290
                        d.rounded_rectangle([cxp - tw / 2 - 34, cyp - 38, cxp + tw / 2 + 34, cyp + 38], radius=20, fill=RED)
                        d.text((cxp - tw / 2, cyp - 27), label.upper(), font=lf, fill=(255, 255, 255))

            if badge:
                bf = _font(36); btw = d.textlength(badge, font=bf)
                d.rounded_rectangle([W - btw - 92, 66, W - 36, 130], radius=16, fill=(16, 14, 40), outline=PURPLE + (255,), width=3)
                d.text((W - btw - 64, 80), badge, font=bf, fill=(255, 255, 255))
            cur = next((c for s, e, c in all_chunks if s <= t < e), all_chunks[-1][2])
            cf = _font(36); twd = d.textlength(cur, font=cf)
            d.rounded_rectangle([(W - twd) / 2 - 22, 962, (W + twd) / 2 + 22, 1014], radius=12, fill=(0, 0, 0, 140))
            d.text(((W - twd) / 2, 970), cur, font=cf, fill=(255, 255, 255))
            # cinematic letterbox + grain
            d.rectangle([0, 0, W, 54], fill=(0, 0, 0))
            d.rectangle([0, H - 54, W, H], fill=(0, 0, 0))
            rng = random.Random(f * 31 + 7)
            for _ in range(110):
                gx, gy = rng.randrange(W), rng.randrange(H)
                v = rng.randrange(90, 200)
                d.point((gx, gy), fill=(v, v, v, 110))
            p = min(1.0, t / total_duration) if total_duration else 1.0
            d.rounded_rectangle([64, H - 26, W - 64, H - 16], radius=5, fill=(255, 255, 255, 45))
            d.rounded_rectangle([64, H - 26, 64 + (W - 128) * p, H - 16], radius=5, fill=PURPLE + (255,))
            writer.append_data(np.asarray(img))
    finally:
        writer.close()

    import motion_maker
    music_path = out_path.replace(".mp4", "_music.wav")
    motion_maker.make_music(total_duration, music_path)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path, "-i", music_path,
                    "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.08[mus];[voice][mus]amix=inputs=2:duration=first[aout]",
                    "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", out_path], check=True, capture_output=True, text=True)
    return out_path
