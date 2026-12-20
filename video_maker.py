"""Faceless vertical Shorts video maker: 1080x1920, animated tech background + karaoke captions + title."""
import math
import subprocess
import textwrap

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

THEMES = {
    "tech": ((10, 18, 55), (35, 80, 220), (0, 220, 255)),
    "gaming": ((42, 8, 62), (150, 40, 220), (255, 60, 160)),
    "ai": ((5, 45, 40), (20, 180, 140), (120, 255, 190)),
    "hacker": ((4, 14, 8), (0, 45, 22), (0, 255, 95)),
}

TERMINAL_LINES = [
    "> nmap -sV target.local",
    "> 22/tcp open  ssh  OpenSSH",
    "> access granted_",
    "> bypassing security... OK",
    "> downloading secret_data...",
    "> upload speed x2 :: 100%",
    "> root@shorts:~# ./run_agent",
    "> decrypting... 256-bit key found",
]


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _base_background(top, mid):
    img = Image.new("RGB", (W, H), top)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / H
        r = int(top[0] + (mid[0] - top[0]) * t)
        g = int(top[1] + (mid[1] - top[1]) * t)
        b = int(top[2] + (mid[2] - top[2]) * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    # grid
    for x in range(0, W, 90):
        draw.line([(x, 0), (x, H)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, H, 90):
        draw.line([(0, y), (W, y)], fill=(255, 255, 255, 14), width=1)
    return img


def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_centered(draw, text, font, y, fill, max_w=W - 140, line_h=1.25):
    for line in _wrap(draw, text, font, max_w):
        tw = draw.textlength(line, font=font)
        draw.text(((W - tw) / 2, y), line, font=font, fill=fill)
        y += int(font.size * line_h)
    return y


def make_video(wav_path, spoken_text, title, theme_name, out_path, duration):
    top, mid, accent = THEMES.get(theme_name, THEMES["tech"])
    base = _base_background(top, mid)
    title_font, cap_font, tag_font = _font(62), _font(64), _font(38, bold=False)

    words = spoken_text.split()
    chunks, i = [], 0
    while i < len(words):
        chunks.append(" ".join(words[i:i + 3]))
        i += 3
    if not chunks:
        chunks = [spoken_text]
    total_w = sum(max(1, len(c.split())) for c in chunks)
    bounds, acc = [], 0
    for c in chunks:
        nxt = acc + len(c.split())
        bounds.append((duration * acc / total_w, duration * nxt / total_w))
        acc = nxt

    n_frames = max(1, int(duration * FPS))
    silent = out_path.replace(".mp4", "_silent.mp4")
    writer = imageio.get_writer(
        silent, fps=FPS, codec="libx264", quality=8,
        ffmpeg_params=["-pix_fmt", "yuv420p", "-preset", "ultrafast"],
        macro_block_size=8,
    )
    try:
        for f in range(n_frames):
            t = f / FPS
            img = base.copy()
            d = ImageDraw.Draw(img, "RGBA")
            # floating glow circles
            for k in range(5):
                cx = (W * (0.15 + 0.18 * k) + 120 * math.sin(t * 0.7 + k * 1.7)) % (W + 300) - 150
                cy = (H * 0.25 + 260 * math.cos(t * 0.5 + k * 2.1) + k * 180) % H
                r = 46 + 18 * math.sin(t + k)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent + (130,), width=6)
            # top badge
            badge = "TECH  |  GAMING  |  AI"
            bw = d.textlength(badge, font=tag_font)
            d.rounded_rectangle([(W - bw) / 2 - 28, 70, (W + bw) / 2 + 28, 140], radius=34,
                                fill=(0, 0, 0, 120), outline=accent + (255,), width=3)
            d.text(((W - bw) / 2, 84), badge, font=tag_font, fill=(255, 255, 255))
            # title
            _draw_centered(d, title, title_font, 230, (255, 255, 255))
            d.rounded_rectangle([140, 560, W - 140, 572], radius=6, fill=accent + (255,))
            # center animation: hacker theme me live terminal, baaki me pulsing play button
            if theme_name == "hacker":
                tx0, ty0, tx1, ty1 = 90, 660, W - 90, 1150
                d.rounded_rectangle([tx0, ty0, tx1, ty1], radius=24, fill=(0, 0, 0, 165), outline=accent + (255,), width=5)
                d.rounded_rectangle([tx0, ty0, tx1, ty0 + 64], radius=24, fill=accent + (60,))
                d.text((tx0 + 28, ty0 + 14), "root@shorts:~  --  hacker_mode", font=_font(34, False), fill=accent + (255,))
                start_line = int(t // 2.2) % len(TERMINAL_LINES)
                for li in range(4):
                    line = TERMINAL_LINES[(start_line + li) % len(TERMINAL_LINES)]
                    shown = line[: max(1, int(12 + (t % 2.2) * 10))] if li == 0 else line
                    col = accent + (255,) if li == 0 else (170, 255, 200, 220)
                    d.text((tx0 + 28, ty0 + 100 + li * 92), shown, font=_font(36, False), fill=col)
                if int(t * 2) % 2 == 0:
                    d.rectangle([tx0 + 30, ty0 + 452, tx0 + 52, ty0 + 486], fill=accent + (255,))
            else:
                cx, cy = W // 2, 880
                pulse = 1.0 + 0.07 * math.sin(t * 3.2)
                r = 170 * pulse
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 110), outline=accent + (255,), width=8)
                d.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25], outline=accent + (70,), width=4)
                d.polygon([(cx - 55, cy - 85), (cx - 55, cy + 85), (cx + 95, cy)], fill=accent + (255,))
            # falling particles (animation feel)
            for k in range(14):
                px = (k * 173 + int(t * 60 * (1 + k % 3))) % W
                py = (k * 311 + int(t * 190 * (1 + k % 4))) % H
                d.ellipse([px, py, px + 7, py + 7], fill=accent + (150,))
            # caption chunk (current highlighted)
            idx = next((j for j, (s, e) in enumerate(bounds) if s <= t < e), len(bounds) - 1)
            prev_t = chunks[idx - 1] if idx > 0 else ""
            cur_t = chunks[idx]
            next_t = chunks[idx + 1] if idx + 1 < len(chunks) else ""
            y = 1280
            if prev_t:
                y = _draw_centered(d, prev_t, _font(44, False), y, (190, 190, 200), line_h=1.2)
            y += 18
            # caption pop animation: chunk ke start pe bada, phir normal
            s0, e0 = bounds[idx]
            prog = min(1.0, (t - s0) / max(0.01, e0 - s0))
            pop_size = int(64 + 14 * math.exp(-prog * 6))
            _draw_centered(d, cur_t, _font(pop_size), y, (255, 230, 0))
            y += int(pop_size * 1.35) + 14
            if next_t:
                _draw_centered(d, next_t, _font(44, False), y, (165, 165, 180), line_h=1.2)
            # progress bar
            p = min(1.0, t / duration) if duration else 1.0
            d.rounded_rectangle([60, H - 90, W - 60, H - 68], radius=11, fill=(255, 255, 255, 60))
            d.rounded_rectangle([60, H - 90, 60 + (W - 120) * p, H - 68], radius=11, fill=accent + (255,))
            writer.append_data(_to_rgb_array(img))
    finally:
        writer.close()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-map", "0:v:0", "-map", "1:a:0", "-shortest", out_path],
                   check=True, capture_output=True, text=True)
    return out_path


def _to_rgb_array(img):
    import numpy as np
    return np.asarray(img)
