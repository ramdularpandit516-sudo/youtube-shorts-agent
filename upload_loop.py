"""Run resumable uploads in a loop until done. Writes progress to output/upload_progress.log."""
import json, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import upload_cinematic, upload_resumable

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "upload_progress.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)

def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_job(job):
    while True:
        st = upload_resumable.load_state(job["key"])
        if st.get("done"):
            log(f"[{job['key']}] DONE {st['url']}")
            return st
        try:
            st = upload_resumable.upload_one(job, max_seconds=300)
            if st.get("done"):
                log(f"[{job['key']}] DONE {st['url']}")
                return st
            log(f"[{job['key']}] checkpoint {st.get('offset',0)/1048576:.0f} MB, continuing...")
        except Exception as e:
            log(f"[{job['key']}] error {str(e)[:200]} - retry in 15s")
            traceback.print_exc()
            time.sleep(15)


def main():
    keys = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            keys = set(a.split("=", 1)[1].split(","))
    for job in upload_cinematic.JOBS:
        if keys and job["key"] not in keys:
            continue
        run_job(job)
    log("ALL DONE")


if __name__ == "__main__":
    main()
