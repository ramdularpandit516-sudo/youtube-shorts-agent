import json, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import upload_cinematic, upload_resumable

BASE = os.path.dirname(os.path.abspath(__file__))
OPT = os.path.join(BASE, "output", "upload_opt")
LOG = os.path.join(BASE, "output", "upload_progress.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)

def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# Map optimized outputs to the original job metadata (title/desc/thumb/category) but with new key+video path
JOBS = []
for src in upload_cinematic.JOBS[1:]:  # v4_film, v3_film
    dst = os.path.join(OPT, os.path.splitext(os.path.basename(src["video"]))[0] + "_upload.mp4")
    j = dict(src)
    j["key"] = src["key"] + "_opt"
    j["video"] = dst
    JOBS.append(j)


def file_stable(path, wait=20):
    if not os.path.exists(path):
        return False
    s1 = os.path.getsize(path)
    if s1 < 10_000_000:
        return False
    time.sleep(wait)
    s2 = os.path.getsize(path) if os.path.exists(path) else 0
    return s1 == s2 and s2 > 10_000_000


def wait_ready(job):
    # ready when encoder finished and file stable
    while True:
        p = job["video"]
        # if a non-opt upload already completed, skip
        base_key = job["key"].replace("_opt", "")
        base_state = upload_resumable.load_state(base_key)
        if base_state.get("done"):
            log(f"[{job['key']}] base already done {base_state.get('url')}")
            return "skip"
        if file_stable(p):
            log(f"[{job['key']}] ready {os.path.getsize(p)/1048576:.0f} MB")
            return "ok"
        # also accept if encode json says rc==0
        sf = os.path.join(OPT, base_key + ".json")
        if os.path.exists(sf):
            try:
                st = json.load(open(sf, encoding="utf-8"))
                if (not st.get("running")) and st.get("rc") == 0 and os.path.exists(p) and os.path.getsize(p) > 10_000_000:
                    log(f"[{job['key']}] encode done per status {os.path.getsize(p)/1048576:.0f} MB")
                    return "ok"
            except Exception:
                pass
        log(f"[{job['key']}] waiting for optimized file...")
        time.sleep(30)


def run_job(job):
    while True:
        st = upload_resumable.load_state(job["key"])
        if st.get("done"):
            log(f"[{job['key']}] DONE {st['url']}")
            return st
        try:
            st = upload_resumable.upload_one(job, max_seconds=600)
            if st.get("done"):
                log(f"[{job['key']}] DONE {st['url']}")
                return st
            off = st.get("offset", 0)
            total = os.path.getsize(job["video"])
            log(f"[{job['key']}] checkpoint {off/1048576:.0f}/{total/1048576:.0f} MB ({off*100/max(1,total):.1f}%)")
        except Exception as e:
            log(f"[{job['key']}] error {str(e)[:220]}")
            traceback.print_exc()
        time.sleep(10)


def main():
    results = []
    for job in JOBS:
        w = wait_ready(job)
        if w == "skip":
            continue
        log(f"[{job['key']}] START UPLOAD")
        r = run_job(job)
        results.append(r)
    # final summary
    log("=== SUMMARY ===")
    for job in JOBS:
        st = upload_resumable.load_state(job["key"])
        if st.get("done"):
            log(f"{job['key']} {st['url']}")
    # also write summary json
    out = []
    for job in JOBS:
        st = upload_resumable.load_state(job["key"])
        if st.get("done"):
            out.append({"key": job["key"], "title": job["title"], "url": st["url"], "video_id": st.get("video_id")})
    with open(os.path.join(BASE, "output", "cinematic_uploads.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    log("ALL DONE")


if __name__ == "__main__":
    main()
