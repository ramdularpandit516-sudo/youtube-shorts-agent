"""Chunked YouTube resumable upload with on-disk checkpoint (survives kills/network resets).
No containsSyntheticMedia field -> no AI tag.
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube_client
from google.auth.transport.requests import AuthorizedSession
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import upload_cinematic

STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "resume_state")
os.makedirs(STATE_DIR, exist_ok=True)
CHUNK = 4 * 1024 * 1024  # 4 MB chunks are resilient on this network
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"


def state_path(key):
    return os.path.join(STATE_DIR, f"{key}.json")


def load_state(key):
    p = state_path(key)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_state(key, state):
    p = state_path(key)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, p)


def create_session(sess, job, size):
    body = {
        "snippet": {
            "title": job["title"][:100],
            "description": job["description"],
            "categoryId": job["category"],
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            # containsSyntheticMedia intentionally omitted (no AI tag)
        },
    }
    r = sess.post(
        UPLOAD_URL,
        headers={
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/mp4",
        },
        data=json.dumps(body).encode("utf-8"),
        timeout=(30, 60),
    )
    r.raise_for_status()
    uri = r.headers.get("Location") or r.headers.get("location")
    if not uri:
        raise RuntimeError("No Location header in resumable session response: " + r.text[:300])
    return {"session_uri": uri, "offset": 0}


def parse_range(resp):
    """Return next byte offset from a 308 response, or None."""
    rng = resp.headers.get("Range") or resp.headers.get("range")
    if not rng:
        return None
    m = re.search(r"bytes\s*=\s*\d+-(\d+)", rng)
    if m:
        return int(m.group(1)) + 1
    return None


def upload_one(job, max_seconds=540):
    key = job["key"]
    video = job["video"]
    size = os.path.getsize(video)
    creds = youtube_client.get_credentials()
    sess = AuthorizedSession(creds)
    state = load_state(key)
    if state.get("done"):
        print(f"[{key}] ALREADY DONE: {state['url']}", flush=True)
        return state

    if not state.get("session_uri"):
        state = create_session(sess, job, size)
        save_state(key, state)
        print(f"[{key}] NEW SESSION, total {size/1048576:.0f} MB", flush=True)

    start_time = time.time()
    errors = 0
    last_pct = -1
    with open(video, "rb") as f:
        while state["offset"] < size:
            if time.time() - start_time > max_seconds:
                print(f"[{key}] PAUSED at {state['offset']/size*100:.1f}% (checkpoint saved, rerun to continue)", flush=True)
                return state
            off = state["offset"]
            chunk = min(CHUNK, size - off)
            f.seek(off)
            data = f.read(chunk)
            if len(data) != chunk:
                raise RuntimeError(f"Short read at {off}: {len(data)} != {chunk}")
            try:
                r = sess.put(
                    state["session_uri"],
                    headers={
                        "Content-Type": "video/mp4",
                        "Content-Range": f"bytes {off}-{off + chunk - 1}/{size}",
                        "Content-Length": str(chunk),
                    },
                    data=data,
                    timeout=(30, 90),
                )
                if r.status_code in (200, 201, 202):
                    info = r.json()
                    vid = info["id"]
                    state["done"] = True
                    state["offset"] = size
                    state["url"] = f"https://youtu.be/{vid}"
                    state["video_id"] = vid
                    save_state(key, state)
                    print(f"[{key}] UPLOAD COMPLETE: {state['url']}", flush=True)
                    yt = build("youtube", "v3", credentials=creds)
                    upload_cinematic.set_thumb(yt, vid, job["thumb"])
                    return state
                if r.status_code == 308:
                    nxt = parse_range(r)
                    if nxt is None or nxt <= off:
                        # server hasn't advanced; retry same offset
                        errors += 1
                        print(f"[{key}] 308 no advance at {off} (err {errors})", flush=True)
                        time.sleep(min(8, errors * 2))
                    else:
                        state["offset"] = nxt
                        errors = 0
                        save_state(key, state)
                        pct = int(nxt / size * 100)
                        if pct // 5 > last_pct // 5:
                            print(f"[{key}] {pct}% ({nxt/1048576:.0f}/{size/1048576:.0f} MB)", flush=True)
                            last_pct = pct
                elif r.status_code in (404, 410):
                    print(f"[{key}] session expired -> restarting from 0", flush=True)
                    state = create_session(sess, job, size)
                    save_state(key, state)
                else:
                    errors += 1
                    print(f"[{key}] HTTP {r.status_code}: {r.text[:160]}", flush=True)
                    time.sleep(min(10, errors * 2))
            except Exception as e:
                errors += 1
                print(f"[{key}] chunk err {errors} at {off}: {str(e)[:140]}", flush=True)
                time.sleep(min(10, errors * 2))
            if errors >= 12:
                print(f"[{key}] too many consecutive errors, checkpoint at {state['offset']}", flush=True)
                return state
    return state


def main():
    keys = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            keys = set(a.split("=", 1)[1].split(","))
    for job in upload_cinematic.JOBS:
        if keys and job["key"] not in keys:
            continue
        try:
            upload_one(job)
        except Exception as e:
            print(f"[{job['key']}] FAILED: {str(e)[:250]}", flush=True)


if __name__ == "__main__":
    main()
