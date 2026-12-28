"""Autonomous pipeline: wait for optimized copies, then checkpoint-upload both to YouTube + set thumbnails."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import upload_cinematic, upload_resumable

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "upload_opt")


def jobs():
    res = []
    for src in upload_cinematic.JOBS[1:]:
        dst = os.path.join(OUT, os.path.splitext(os.path.basename(src["video"]))[0] + "_upload.mp4")
        j = dict(src)
        j["key"] = src["key"] + "_opt"
        j["video"] = dst
        res.append(j)
    return res


def ready(job):
    sf = os.path.join(OUT, job["key"].replace("_opt", "") + ".json")
    if not os.path.exists(sf):
        return False
    try:
        st = json.load(open(sf, encoding="utf-8"))
        return (not st.get("running")) and st.get("rc") == 0 and os.path.exists(job["video"])
    except Exception:
        return False


def main():
    js = jobs()
    while not all(ready(j) for j in js):
        print("waiting for optimized encodes ...", flush=True)
        time.sleep(20)
    for j in js:
        print(f"[{j['key']}] START {os.path.getsize(j['video'])/1048576:.0f} MB", flush=True)
        while True:
            try:
                st = upload_resumable.upload_one(j, max_seconds=3600)
                if st.get("done"):
                    print(f"[{j['key']}] LIVE: {st['url']}", flush=True)
                    break
            except Exception as e:
                print(f"[{j['key']}] retry wrapper: {str(e)[:200]}", flush=True)
            time.sleep(10)
    print("ALL OPTIMIZED UPLOADS DONE", flush=True)


if __name__ == "__main__":
    main()
