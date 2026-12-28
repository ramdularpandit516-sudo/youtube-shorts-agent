"""Create upload-friendly copies of the finished Sun films (same visuals/audio, lower redundant bitrate).
Originals are never modified. YouTube re-encodes 1080p to ~5 Mbps anyway, so 28 Mbps source is wasted upload bandwidth.
"""
import json, os, subprocess, sys, time
import imageio_ffmpeg

BASE = r"C:\Users\Purav raj\journey-of-sun-video"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "upload_opt")
os.makedirs(OUT, exist_ok=True)
EXE = imageio_ffmpeg.get_ffmpeg_exe()

JOBS = [
    ("v4_film", os.path.join(BASE, "v4", "out", "JourneyOfTheSun_v4_film_1080p.mp4"),
     os.path.join(OUT, "JourneyOfTheSun_v4_film_upload.mp4")),
    ("v3_film", os.path.join(BASE, "v3", "out", "journey-of-the-sun-kaal-viman-v3.mp4"),
     os.path.join(OUT, "journey-of-the-sun-kaal-viman-v3_upload.mp4")),
]


def status_file(key):
    return os.path.join(OUT, f"{key}.json")


def encode(key, src, dst):
    sf = status_file(key)
    st = {"key": key, "running": True, "dst": dst, "src_mb": round(os.path.getsize(src) / 1048576)}
    cmd = [EXE, "-y", "-i", src,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    while p.poll() is None:
        time.sleep(15)
        st["out_mb"] = round(os.path.getsize(dst) / 1048576, 1) if os.path.exists(dst) else 0
        with open(sf, "w", encoding="utf-8") as f:
            json.dump(st, f)
    err = p.stderr.read()
    st = {"key": key, "running": False, "rc": p.returncode, "dst": dst,
          "out_mb": round(os.path.getsize(dst) / 1048576, 1) if os.path.exists(dst) else 0,
          "err": err[-400:] if p.returncode else ""}
    with open(sf, "w", encoding="utf-8") as f:
        json.dump(st, f)
    print(f"[{key}] rc={p.returncode} {st['out_mb']} MB", flush=True)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        encode(sys.argv[2], sys.argv[3], sys.argv[4])
        return
    procs = [subprocess.Popen([sys.executable, "-u", os.path.abspath(__file__),
                               "--child", k, s, d]) for k, s, d in JOBS]
    for p in procs:
        p.wait()
    print("ALL ENCODES DONE", flush=True)


if __name__ == "__main__":
    main()
