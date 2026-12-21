"""Long video maker (1920x1080 landscape): scene-by-scene animation, bullets typing-in,
animated side visual, karaoke captions, chapter progress. Viewer bore na ho isliye har
8-12 sec me scene/visual badalta hai."""
import math
import subprocess

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

PALETTES = {
    "tech": ((10, 18, 55), (35, 80, 220), (0, 220, 255)),
    "gaming": ((42, 8, 62), (150, 40, 220), (255, 60, 160)),
    "ai": ((5, 45, 40), (20, 180, 140), (120, 255, 190)),
    "hacker": ((4, 14, 8), (0, 45, 22), (0, 255, 95)),
}
TERMINAL = ["> access granted_", "> bypassing... OK", "> speed x2 :: 100%", "> root@shorts:~#", "> decrypting key..."]


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _base(top, mid):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(top[0] + (mid[0] - top[0]) * t),
                                        int(top[1] + (mid[1] - top[1]) * t),
                                        int(top[2] + (mid[2] - top[2]) * t)))
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255))
    return img


def _wrap(d, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = f"{cur} {w}".strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def make_long_video(wav_path, scenes, scene_durations, title, theme, out_path, total_duration):
    """scenes: [{heading, bullets[], spoken_text}] ; scene_durations aligned list."""
    top, mid, accent = PALETTES.get(theme, PALETTES["tech"])
    base = _base(top, mid)
    starts, acc = [], 0.0
    for dur in scene_durations:
        starts.append(acc); acc += dur

    # caption chunks per scene with global timing
    all_chunks = []  # (start, end, text)
    for si, scene in enumerate(scenes):
        words = scene["spoken_text"].split()
        chunks = [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)] or [scene["spoken_text"]]
        tw = sum(len(c.split()) for c in chunks)
        a = 0
        for c in chunks:
            nxt = a + len(c.split())
            all_chunks.append((starts[si] + scene_durations[si] * a / tw,
                               starts[si] + scene_durations[si] * nxt / tw, c))
            a = nxt

    n_frames = max(1, int(total_duration * FPS))
    silent = out_path.replace(".mp4", "_silent.mp4")
    writer = imageio.get_writer(silent, fps=FPS, codec="libx264", quality=8,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-preset", "ultrafast"], macro_block_size=8)
    try:
        for f in range(n_frames):
            t = f / FPS
            img = base.copy()
            d = ImageDraw.Draw(img, "RGBA")
            si = max(i for i, s in enumerate(starts) if s <= t)
            scene = scenes[si]
            local = (t - starts[si]) / max(0.01, scene_durations[si])  # 0..1 in scene

            # animated side visual (right): rotating rings + particles
            cx, cy = 1560, 470
            for k in range(3):
                rr = 90 + k * 55 + 12 * math.sin(t * 2 + k)
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=accent + (200 - k * 55,), width=7)
            for k in range(10):
                px = 1250 + (k * 97 + int(t * 45 * (1 + k % 3))) % 520
                py = (k * 131 + int(t * 150 * (1 + k % 4))) % H
                d.ellipse([px, py, px + 8, py + 8], fill=accent + (170,))
            d.text((cx - 52, cy - 26), f"{si + 1:02d}", font=_font(74), fill=(255, 255, 255))

            # header: chapter
            d.text((70, 52), f"CHAPTER {si + 1}/{len(scenes)}", font=_font(38), fill=accent + (255,))
            d.text((W - 520, 52), "TECH | GAMING | AI", font=_font(34, False), fill=(220, 220, 230))
            # scene heading (pop in first 15%)
            hsize = int(58 + 16 * math.exp(-local * 7))
            y = 130
            for line in _wrap(d, scene["heading"], _font(hsize), 1150):
                d.text((70, y), line, font=_font(hsize), fill=(255, 255, 255)); y += int(hsize * 1.2)
            y += 26
            # bullets appear one by one within scene
            bullets = scene.get("bullets", [])
            for bi, b in enumerate(bullets):
                if local < 0.06 + bi * 0.30:
                    continue
                active = int(local / 0.30) == bi + 1 or (bi == len(bullets) - 1 and local >= 0.06 + bi * 0.30)
                col = (255, 230, 0) if active else (235, 235, 245)
                d.ellipse([76, y + 14, 96, y + 34], fill=accent + (255,))
                for line in _wrap(d, b, _font(42, bold=active), 1050):
                    d.text((120, y), line, font=_font(42, bold=active), fill=col); y += 56
                y += 22
            # hacker terminal strip bottom-left when hacker theme
            if theme == "hacker":
                d.rounded_rectangle([60, 830, 900, 930], radius=16, fill=(0, 0, 0, 150), outline=accent + (255,), width=3)
                line = TERMINAL[int(t // 2) % len(TERMINAL)]
                d.text((84, 862), line, font=_font(34, False), fill=accent + (255,))
            # caption (karaoke) bottom center
            cur = next((c for s, e, c in all_chunks if s <= t < e), all_chunks[-1][2])
            cf = _font(40)
            twd = d.textlength(cur, font=cf)
            d.rounded_rectangle([(W - twd) / 2 - 26, 952, (W + twd) / 2 + 26, 1012], radius=14, fill=(0, 0, 0, 140))
            d.text(((W - twd) / 2, 962), cur, font=cf, fill=(255, 230, 0))
            # overall progress
            p = min(1.0, t / total_duration) if total_duration else 1.0
            d.rounded_rectangle([60, H - 34, W - 60, H - 20], radius=7, fill=(255, 255, 255, 60))
            d.rounded_rectangle([60, H - 34, 60 + (W - 120) * p, H - 20], radius=7, fill=accent + (255,))
            # title small top-center first scene only
            if si == 0:
                tf = _font(34)
                tw2 = d.textlength(title, font=tf)
                if tw2 < W - 300:
                    d.text(((W - tw2) / 2, 18), title, font=tf, fill=(255, 255, 255))
            import numpy as np
            writer.append_data(np.asarray(img))
    finally:
        writer.close()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-map", "0:v:0", "-map", "1:a:0", "-shortest", out_path],
                   check=True, capture_output=True, text=True)
    return out_path
