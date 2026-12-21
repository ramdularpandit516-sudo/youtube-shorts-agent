"""Full motion-graphics long video maker (1920x1080) + thumbnail + background beat.
Har 2-3 second me visual badalta hai: animated phone mockup (typing keyboard),
kinetic big words, equalizer bars, scrolling grid, scene flashes — viewer bore nahi hota."""
import math
import subprocess

import imageio_ffmpeg
import imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

PALETTES = [
    ((18, 6, 48), (90, 20, 160), (255, 60, 180)),    # magenta gaming
    ((8, 24, 60), (30, 90, 220), (0, 220, 255)),     # blue tech
    ((4, 16, 10), (0, 55, 28), (0, 255, 95)),        # hacker green
    ((45, 20, 4), (180, 80, 10), (255, 180, 40)),    # orange viral
]
KINETIC_DEFAULT = ["SECRET!", "VIRAL!", "100% FREE", "SHOCKING!", "PRO TRICK", "2026 UPDATE"]


def _font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _bg(top, mid, accent, t):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(top[0] + (mid[0] - top[0]) * f),
                                        int(top[1] + (mid[1] - top[1]) * f),
                                        int(top[2] + (mid[2] - top[2]) * f)))
    off = int(t * 45) % 90
    for x in range(-90, W, 90):
        d.line([(x + off, 0), (x + off - 180, H)], fill=(255, 255, 255))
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


def make_music(duration, out_path):
    """Trending-style copyright-free beat (Am-F-C-G trap loop) WAV me. Returns path."""
    import numpy as np
    sr = 24000
    n = int(duration * sr)
    audio = np.zeros(n, dtype=np.float64)
    bpm = 116
    beat = 60.0 / bpm
    chords = [(110.0, "A"), (87.31, "F"), (130.81, "C"), (98.0, "G")]  # roots A F C G
    bar = beat * 4
    rng = np.random.default_rng(7)
    t_all = np.arange(n) / sr
    for start in np.arange(0, duration, bar):
        ci = int(start // bar) % 4
        root = chords[ci][0]
        i0, i1 = int(start * sr), min(n, int((start + bar) * sr))
        if i1 <= i0:
            break
        tt = t_all[i0:i1] - start
        # chord pad (root, fifth, octave, third-ish) soft
        seg = np.zeros(i1 - i0)
        for mult, vol in [(1, 0.20), (1.5, 0.12), (2, 0.10), (2.5, 0.06)]:
            seg += vol * np.sin(2 * np.pi * root * mult * tt)
        env = np.minimum(1, tt / 0.15) * np.minimum(1, (bar - tt) / 0.25 + 0.2)
        audio[i0:i1] += seg * env
        # kick on each beat
        for b in np.arange(start, start + bar, beat):
            ki = int(b * sr); klen = int(0.22 * sr); k1 = min(n, ki + klen)
            if k1 > ki:
                kt = np.arange(k1 - ki) / sr
                freq = 130 * np.exp(-kt * 18) + 45
                audio[ki:k1] += 0.55 * np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-kt * 10)
        # hats offbeat
        for b in np.arange(start + beat / 2, start + bar, beat):
            hi = int(b * sr); hlen = int(0.05 * sr); h1 = min(n, hi + hlen)
            if h1 > hi:
                audio[hi:h1] += 0.10 * rng.standard_normal(h1 - hi) * np.exp(-np.arange(h1 - hi) / (0.012 * sr))
    audio = audio / (np.max(np.abs(audio)) + 1e-9) * 0.8
    import wave as wavlib
    with wavlib.open(out_path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    return out_path


def make_motion_video(wav_path, scenes, scene_durations, title, out_path, total_duration, keywords=None):
    keywords = [k for k in (keywords or []) if len(k) > 4][:8] or KINETIC_DEFAULT
    starts, acc = [], 0.0
    for dur in scene_durations:
        starts.append(acc); acc += dur
    all_chunks = []
    scene_words = []
    for si, scene in enumerate(scenes):
        words = scene["spoken_text"].split()
        scene_words.append(words)
        chunks = [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)] or [scene["spoken_text"]]
        tw = sum(len(c.split()) for c in chunks); a = 0
        for c in chunks:
            nxt = a + len(c.split())
            all_chunks.append((starts[si] + scene_durations[si] * a / tw, starts[si] + scene_durations[si] * nxt / tw, c))
            a = nxt
    bases = [_bg(p[0], p[1], p[2], 0) for p in PALETTES]
    n_frames = max(1, int(total_duration * FPS))
    silent = out_path.replace(".mp4", "_silent.mp4")
    writer = imageio.get_writer(silent, fps=FPS, codec="libx264", quality=8,
                                ffmpeg_params=["-pix_fmt", "yuv420p", "-preset", "ultrafast"], macro_block_size=8)
    import numpy as np
    try:
        for f in range(n_frames):
            t = f / FPS
            si = max(i for i, s in enumerate(starts) if s <= t)
            top, mid, accent = PALETTES[si % len(PALETTES)]
            img = _bg(top, mid, accent, t)
            d = ImageDraw.Draw(img, "RGBA")
            scene = scenes[si]
            local = (t - starts[si]) / max(0.01, scene_durations[si])

            # kinetic big word (har 4 sec naya, pop-in)
            seg = int(t // 4)
            word = keywords[seg % len(keywords)].upper()
            wprog = (t % 4) / 4
            wsize = int(120 + 46 * math.exp(-(t % 4) * 3.5))
            wf_ = _font(wsize)
            wtw = d.textlength(word, font=wf_)
            alpha = int(235 if wprog < 0.72 else 235 * (1 - (wprog - 0.72) / 0.28))
            if wtw < W - 120:
                d.text(((W - wtw) / 2, 268), word, font=wf_, fill=accent + (max(0, alpha),),
                       stroke_width=6, stroke_fill=(0, 0, 0, alpha))

            # header
            d.text((70, 48), f"CHAPTER {si + 1}/{len(scenes)}", font=_font(38), fill=accent + (255,))
            d.text((W - 540, 48), "TECH | GAMING | AI", font=_font(34, False), fill=(225, 225, 235))

            # scene heading pop
            hsize = int(56 + 18 * math.exp(-local * 7))
            y = 108
            for line in _wrap(d, scene["heading"], _font(hsize), 1180):
                d.text((70, y), line, font=_font(hsize), fill=(255, 255, 255)); y += int(hsize * 1.18)
            y += 24
            for bi, b in enumerate(scene.get("bullets", [])):
                if local < 0.05 + bi * 0.28:
                    continue
                active = int(local / 0.28) == bi + 1
                col = (255, 230, 0) if active else (240, 240, 250)
                d.ellipse([76, y + 13, 96, y + 33], fill=accent + (255,))
                for line in _wrap(d, b, _font(41, bold=active), 1060):
                    d.text((118, y), line, font=_font(41, bold=active), fill=col); y += 54
                y += 20

            # animated phone mockup (right) with typing + keyboard highlight
            px0, py0, px1, py1 = 1380, 150, 1810, 880
            d.rounded_rectangle([px0, py0, px1, py1], radius=44, fill=(8, 8, 14), outline=accent + (255,), width=6)
            d.rounded_rectangle([px0 + 18, py0 + 66, px1 - 18, py1 - 18], radius=30, fill=(22, 24, 38))
            d.rectangle([px0 + 150, py0 + 18, px0 + 280, py0 + 44], fill=(30, 30, 40))
            shown_words = scene_words[si][: int(len(scene_words[si]) * min(1, local * 1.05))]
            typed = " ".join(shown_words[-16:])
            ty = py0 + 92
            for line in _wrap(d, typed, _font(27, False), 380)[:5]:
                d.text((px0 + 38, ty), line, font=_font(27, False), fill=(230, 240, 255)); ty += 38
            # keyboard grid
            rows, cols = 4, 8
            kw_, kh_ = 44, 52
            active_key = int(t * 3) % (rows * cols)
            for r in range(rows):
                for c in range(cols):
                    kx = px0 + 34 + c * (kw_ + 6); ky = py1 - 300 + r * (kh_ + 8)
                    idx = r * cols + c
                    fill = accent + (255,) if idx == active_key else (52, 58, 82, 255)
                    d.rounded_rectangle([kx, ky, kx + kw_, ky + kh_], radius=9, fill=fill)
                    ch = chr(97 + idx % 26)
                    d.text((kx + 14, ky + 10), ch, font=_font(26), fill=(10, 10, 16) if idx == active_key else (215, 225, 245))

            # equalizer bars (music feel)
            for k in range(22):
                bh = int(18 + 52 * abs(math.sin(t * 3.1 + k * 1.37)) * abs(math.cos(t * 1.7 + k)))
                bx = 70 + k * 34
                d.rounded_rectangle([bx, 892 - bh, bx + 20, 892], radius=8, fill=accent + (190,))

            # caption karaoke
            cur = next((c for s, e, c in all_chunks if s <= t < e), all_chunks[-1][2])
            cf = _font(40); twd = d.textlength(cur, font=cf)
            d.rounded_rectangle([(W - twd) / 2 - 26, 946, (W + twd) / 2 + 26, 1006], radius=14, fill=(0, 0, 0, 150))
            d.text(((W - twd) / 2, 956), cur, font=cf, fill=(255, 230, 0))
            # flash at scene start
            if local < 0.012:
                d.rectangle([0, 0, W, H], fill=(255, 255, 255, 110))
            p = min(1.0, t / total_duration) if total_duration else 1.0
            d.rounded_rectangle([60, H - 32, W - 60, H - 19], radius=7, fill=(255, 255, 255, 60))
            d.rounded_rectangle([60, H - 32, 60 + (W - 120) * p, H - 19], radius=7, fill=accent + (255,))
            writer.append_data(np.asarray(img))
    finally:
        writer.close()

    music_path = out_path.replace(".mp4", "_music.wav")
    make_music(total_duration, music_path)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", wav_path, "-i", music_path,
                    "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.16[mus];[voice][mus]amix=inputs=2:duration=first[aout]",
                    "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", out_path], check=True, capture_output=True, text=True)
    return out_path


def make_thumbnail(title, out_path):
    """1280x720 viral thumbnail: bada 3D-style text, badge, phone mockup."""
    tw_, th_ = 1280, 720
    img = Image.new("RGB", (tw_, th_), (24, 6, 52))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(th_):
        f = y / th_
        d.line([(0, y), (tw_, y)], fill=(int(24 + 66 * f), int(6 + 14 * f), int(52 + 108 * f)))
    for k in range(7):
        cx, cy = 120 + k * 180, 90 + (k % 3) * 230
        d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], outline=(255, 60, 180, 170), width=7)
    # badge
    d.rounded_rectangle([52, 48, 470, 122], radius=30, fill=(255, 45, 45))
    d.text((84, 64), "2026 KA VIRAL TRICK", font=_font(38), fill=(255, 255, 255))
    # title big text left
    words = title.replace("|", " ").split()
    lines, cur = [], ""
    tf = _font(84)
    for w in words:
        trial = f"{cur} {w}".upper().strip()
        if d.textlength(trial, font=tf) <= 760 or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w.upper()
        if len(lines) >= 3:
            break
    if cur and len(lines) < 3:
        lines.append(cur)
    y = 170
    for line in lines:
        d.text((52, y), line, font=tf, fill=(255, 235, 0), stroke_width=7, stroke_fill=(0, 0, 0))
        y += 102
    d.text((52, y + 18), "100% FREE  •  NO APP  •  SECRET", font=_font(40), fill=(255, 255, 255))
    # phone mockup right
    px0, py0, px1, py1 = 930, 120, 1210, 660
    d.rounded_rectangle([px0, py0, px1, py1], radius=36, fill=(10, 10, 16), outline=(0, 220, 255), width=6)
    d.rounded_rectangle([px0 + 16, py0 + 56, px1 - 16, py1 - 16], radius=24, fill=(24, 26, 42))
    d.rectangle([px0 + 96, py0 + 16, px1 - 96, py0 + 38], fill=(40, 40, 56))
    for r in range(4):
        for c in range(6):
            kx = px0 + 30 + c * 40; ky = py1 - 250 + r * 56
            hl = (r * 6 + c) % 7 == 0
            d.rounded_rectangle([kx, ky, kx + 34, ky + 44], radius=8,
                                fill=(255, 60, 180) if hl else (54, 60, 86))
    d.text((px0 + 34, py0 + 84), "AI MAGIC", font=_font(34), fill=(0, 220, 255))
    d.text((px0 + 34, py0 + 132), "ON", font=_font(30), fill=(255, 255, 255))
    img.save(out_path, quality=92)
    return out_path
