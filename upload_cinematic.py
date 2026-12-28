"""Upload pre-rendered cinematic Sun films (NO AI disclosure tag).
Viral Hinglish titles/descriptions + chosen CTR thumbnails + chunked resumable upload.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube_client
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)

JOBS = [
    {
        "key": "v4_trailer",
        "video": r"C:\Users\Purav raj\journey-of-sun-video\v4\out\JourneyOfTheSun_v4_trailer_1080p.mp4",
        "thumb": r"C:\Users\Purav raj\journey-of-sun-video\v4\out\v4_ctr_thumb_C_8min20.jpg",
        "title": "Suraj Abhi Mara To? 8 Min 20 Sec Baad Pata Chalega | Journey of the Sun TRAILER",
        "description": """Suraj abhi mar jaye to bhi humein 8 minute 20 second tak pata hi nahi chalega... aur uske baad kya hoga? 🌞🔥

Ye hai 'Journey of the Sun' ka cinematic trailer — suraj ke andar 15 MILLION °C, uska 5 billion saal baad ka end, aur light rukne ke baad ki woh khaufnaak chuppi.

🎬 Pura 12 minute ka full film channel par dekho: Journey of the Sun (Full Film)
🌌 Suraj ki maut, red giant, aur kaal viman ka safar ek hi jagah.

Comment mein batao: agar kal suraj bujh jaye, tum sabse pehle kya karoge? 👇

#Suraj #JourneyOfTheSun #SpaceHindi #SolarSystem #Cinematic #ViralVideo""",
        "hashtags": ["#Suraj", "#JourneyOfTheSun", "#SpaceHindi", "#SolarSystem", "#Cinematic"],
        "category": "27",  # Education
    },
    {
        "key": "v4_film",
        "video": r"C:\Users\Purav raj\journey-of-sun-video\v4\out\JourneyOfTheSun_v4_film_1080p.mp4",
        "thumb": r"C:\Users\Purav raj\journey-of-sun-video\v4\out\v4_ctr_thumb_A_15million.jpg",
        "title": "15 MILLION °C — Suraj Ke Andar Kya Chhupa Hai? | Journey of the Sun (Full Film)",
        "description": """15 MILLION degree Celsius... suraj ke andar kya chal raha hai, aur jab ye mar jayega to zameen par kya bachega? 🌞🔥

'Journey of the Sun' — ek cinematic safar suraj ke janm se lekar uski maut tak:
☀️ Suraj ke core me 15 million °C ka raaz
⏳ 5 billion saal baad red giant kyun banega?
🕗 Agar suraj abhi mara to 8 min 20 sec tak kyun nahi pata chalega?
🌍 Uske baad zameen, grah aur insaan ka kya hoga?

Pura 12 minute ka film bina bore kiye, cinematic visuals + Hindi narration ke saath.
Pehle 30 second me hi samajh jao — isliye end tak dekho.

Comment mein likho "SURA" agar tum size aur temperature ka sach jaanna chahte ho 👇
Aur aise space documentaries ke liye channel ko subscribe karo. 🚀

#Suraj #15MillionDegrees #JourneyOfTheSun #SpaceHindi #SolarSystem #ScienceHindi #Cinematic""",
        "hashtags": ["#Suraj", "#15MillionDegrees", "#JourneyOfTheSun", "#SpaceHindi", "#ScienceHindi"],
        "category": "27",
    },
    {
        "key": "v3_film",
        "video": r"C:\Users\Purav raj\journey-of-sun-video\v3\out\journey-of-the-sun-kaal-viman-v3.mp4",
        "thumb": r"C:\Users\Purav raj\journey-of-sun-video\v3\out\v3_ctr_thumb_A_mar_chuka.jpg",
        "title": "Suraj Mar Chuka Hai? — Kaal Viman | Journey of the Sun (10 Min Cinematic Film)",
        "description": """Kya suraj mar chuka hai? Agar haan, to hum abhi zinda kyun hain? 🟠☄️

'Kaal Viman' — suraj ki maut, 4.6 billion saal purani umar, aur uske aakhri lamhon ki cinematic kahani.

🔥 Suraj ka janm kaise hua?
⏳ 4.6 billion saal baad ab kis stage par hai?
🟠 Red sun + flare ring ka matlab kya?
🌌 5 billion saal baad jab ye bujhega, tab kya hoga?

10 minute ka pura cinematic film — space, science aur kahani ek saath.
Comment mein batao: suraj ki maut ke baad kya hoga, tumhara andaza kya hai? 👇
Aise cinematic space films ke liye subscribe karo. 🚀

#Suraj #KaalViman #JourneyOfTheSun #SpaceHindi #RedGiant #Cinematic #ScienceHindi""",
        "hashtags": ["#Suraj", "#KaalViman", "#JourneyOfTheSun", "#SpaceHindi", "#RedGiant"],
        "category": "27",
    },
]


def upload_one(yt, job, creds):
    video = job["video"]
    thumb = job["thumb"]
    if not os.path.exists(video):
        print("MISSING VIDEO:", video, flush=True)
        return None
    if not os.path.exists(thumb):
        print("MISSING THUMB:", thumb, flush=True)
        return None

    body = {
        "snippet": {
            "title": job["title"][:100],
            "description": job["description"] + "\n\n" + " ".join(job["hashtags"]),
            "categoryId": job["category"],
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            # NOTE: containsSyntheticMedia intentionally NOT set (no AI tag)
        },
    }
    size_mb = os.path.getsize(video) / 1048576
    print(f"\n[{job['key']}] uploading {size_mb:.0f} MB ... title: {job['title'][:60]}", flush=True)
    media = MediaFileUpload(video, chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    last_pct = -1
    for attempt in range(1, 12):
        try:
            while resp is None:
                status, resp = req.next_chunk()
                if status:
                    pct = int(status.progress() * 100)
                    if pct // 5 > last_pct // 5:
                        print(f"  [{job['key']}] {pct}%", flush=True)
                    last_pct = pct
            break
        except Exception as e:
            print(f"  [{job['key']}] chunk error attempt {attempt}: {str(e)[:160]}", flush=True)
            if attempt >= 11:
                raise
            time.sleep(min(10, attempt * 2))
            # recreate request on hard failure after 4 retries
            if attempt % 4 == 0:
                media = MediaFileUpload(video, chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None

    vid = resp["id"]
    url = f"https://youtu.be/{vid}"
    print(f"  [{job['key']}] UPLOADED: {url}", flush=True)
    for attempt in range(1, 6):
        try:
            yt.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(thumb, mimetype="image/jpeg"),
            ).execute()
            print(f"  [{job['key']}] THUMBNAIL SET OK: {os.path.basename(thumb)}", flush=True)
            break
        except Exception as e:
            print(f"  [{job['key']}] thumb retry {attempt}: {str(e)[:120]}", flush=True)
            time.sleep(2)
    return {"key": job["key"], "title": job["title"], "url": url, "thumb": thumb}


def set_thumb(yt, video_id, thumb_path):
    for attempt in range(1, 6):
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg"),
            ).execute()
            print("  THUMBNAIL SET OK:", video_id, os.path.basename(thumb_path), flush=True)
            return True
        except Exception as e:
            print(f"  thumb retry {attempt}: {str(e)[:120]}", flush=True)
            time.sleep(2)
    return False


def main():
    creds = youtube_client.get_credentials()
    yt = build("youtube", "v3", credentials=creds)
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    if a_thumb := [a for a in sys.argv[1:] if a.startswith("--thumb=")]:
        spec = a_thumb[0].split("=", 1)[1].rsplit(":", 1)
        set_thumb(yt, spec[0], spec[1])
    results = []
    for job in JOBS:
        if only and job["key"] not in only:
            continue
        try:
            r = upload_one(yt, job, creds)
            if r:
                results.append(r)
        except Exception as e:
            print(f"[{job['key']}] FAILED: {str(e)[:250]}", flush=True)
    if results:
        with open(os.path.join(OUT, "cinematic_uploads.json"), "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n=== RESULTS ===", flush=True)
    for r in results:
        print(r["key"], r["url"], flush=True)


if __name__ == "__main__":
    main()
