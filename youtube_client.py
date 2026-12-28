"""YouTube OAuth + upload + analytics. Credentials: client_secret.json (tum Google Cloud se banaoge) -> token.json auto banta hai. Dono files gitignored hain."""
import os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
SECRET = os.path.join(HERE, "client_secret.json")
TOKEN = os.path.join(HERE, "token.json")


def has_credentials_file():
    return os.path.exists(SECRET) or os.path.exists(TOKEN)


def get_credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if os.path.exists(TOKEN):
        creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if not creds or not creds.valid:
        refreshed = False
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                refreshed = True
            except Exception:
                creds = None  # token revoked/expired -> fresh browser login
        if not refreshed:
            if not os.path.exists(SECRET):
                return None
            flow = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return creds


def upload_short(creds, video_path, title, description, hashtags, category_id="28"):
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description + "\n\n" + " ".join(hashtags),
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        },
    }
    media = MediaFileUpload(video_path, chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    try:
        resp = req.execute()
    except Exception:
        body["status"].pop("containsSyntheticMedia", None)
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = req.execute()
    return f"https://youtu.be/{resp['id']}"


def get_trending_titles(creds, days=7, per_query=4):
    """YouTube pe pichhle kuch din me sabse zyada views wale tech/gaming videos ke titles — inspiration ke liye."""
    from datetime import date, timedelta
    from googleapiclient.discovery import build

    yt = build("youtube", "v3", credentials=creds)
    after = (date.today() - timedelta(days=days)).isoformat() + "T00:00:00Z"
    out = []
    for q, theme, cat in [("tech tips smartphone tricks", "tech", "28"), ("gaming tips BGMI tricks", "gaming", "20")]:
        res = yt.search().list(
            part="snippet", q=q, type="video", videoDuration="short",
            order="viewCount", publishedAfter=after, maxResults=per_query, relevanceLanguage="hi",
        ).execute()
        for it in res.get("items", []):
            out.append((theme, it["snippet"]["title"], cat))
    return out


GOAL_SUBS, GOAL_DAYS = 1_000_000, 90
GOAL_START = date(2026, 12, 20)


def analysing_report(creds):
    """Channel ke pichhle 28 din ke Shorts numbers + diagnosis report."""
    from datetime import date, timedelta
    from googleapiclient.discovery import build

    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=28)
    an = build("youtubeAnalytics", "v2", credentials=creds)
    res = an.reports().query(
        ids="channel==MINE", startDate=str(start), endDate=str(end),
        metrics="views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained,comments,shares",
    ).execute()
    rows = res.get("rows", [[0] * 7])[0]
    labels = ["views", "watch_minutes", "avg_view_duration_sec", "likes", "subs_gained", "comments", "shares"]
    m = dict(zip(labels, rows))

    yt = build("youtube", "v3", credentials=creds)
    ch = yt.channels().list(part="statistics", mine=True).execute()["items"][0]["statistics"]
    m["total_subs"] = int(ch.get("subscriberCount", 0))

    avg_dur = float(m["avg_view_duration_sec"] or 0)
    tips = []
    if avg_dur < 18:
        tips.append("Avg view duration bahut kam hai: pehle 3 second ki hook kamzor hai. Agli script me pehla sentence sawal/shocking fact se shuru karo, intro bilkul nahi.")
    elif avg_dur < 30:
        tips.append("Retention beech me gir raha hai: script ke beech me har 8-10 sec me naya point/pattern-break lao.")
    else:
        tips.append("Retention achha hai is range ke liye: isi hook style ko repeat karke dusre topics par try karo.")
    if m["views"] and m["likes"] and m["views"] > 0 and (m["likes"] / max(m["views"], 1)) < 0.03:
        tips.append("Like rate kam hai: end me specific sawal poochho jiska jawab comment me dena easy ho.")
    if m["subs_gained"] == 0 and m["views"]:
        tips.append("Views aakar subs nahi badh rahe: end CTA me channel ki ek-line promise bolo ('roz tech tip ke liye follow karo').")

    lines = [
        f"# Views Analysis Report ({start} to {end})",
        "",
        f"- Views (28 din): {m['views']}",
        f"- Watch minutes: {m['watch_minutes']}",
        f"- Avg view duration: {avg_dur:.1f} sec  (~40 sec video ke hisaab se {avg_dur/40*100:.0f}% retention)",
        f"- Likes: {m['likes']} | Comments: {m['comments']} | Shares: {m['shares']}",
        f"- Subscribers gained: {m['subs_gained']} | Total subs: {m['total_subs']}",
        "",
        "## Diagnosis — views kyun nahi aa rahe, next video me kya badlega",
    ] + [f"- {t}" for t in tips] + [
        "",
        "Note: Shorts me CTR thumbnail wala metric nahi hota; views zyada tar 3 cheezon par hote hain — pehle 2 sec ki hook, avg retention %, aur shares/comments. Ye teeno upar wali tips me covered hain.",
    ]

    # --- 1 Million Subscribers in 90 Days — Goal Tracker ---
    elapsed = max(0, (date.today() - GOAL_START).days)
    left = max(1, GOAL_DAYS - elapsed)
    remaining = max(0, GOAL_SUBS - m["total_subs"])
    need_per_day = remaining / left
    gained_28d = float(m["subs_gained"] or 0)
    pace = gained_28d / 28
    views_28d = float(m["views"] or 0)
    conv = (gained_28d / views_28d) if views_28d else 0  # subs per view
    views_needed_total = (remaining / conv) if conv > 0 else 0
    goal_lines = [
        "",
        "## 🎯 Goal Tracker — 1 Million Subscribers in 90 Days",
        f"- Goal start: {GOAL_START} | End date: {GOAL_START + timedelta(days=GOAL_DAYS)}",
        f"- Abhi subs: {m['total_subs']:,} | Bache hue: {remaining:,} | Din bache: {left}",
        f"- Zarurat: **{need_per_day:,.0f} subs/roz** aane chahiye",
        f"- Abhi ki pace: {pace:.2f} subs/roz (pichhle 28 din me +{gained_28d:,.0f})",
        f"- Views->Sub conversion abhi: {conv*100:.3f}% (har 1,000 views pe ~{conv*1000:.1f} subs)",
        f"- Isi conversion pe goal ke liye views chahiye: ~{views_needed_total:,.0f} total ({views_needed_total/left:,.0f}/roz)",
        f"- Isi pace pe 90 din me total subs honge: ~{m['total_subs'] + pace*GOAL_DAYS:,.0f}",
        "",
        "Sacchai: 1M/90 din ke liye ek bada viral breakout chahiye hoga — roz 3 consistent Shorts + trending topic + first-3-sec hook + retention hi us raaste ke 4 tools hain. Goal tracker roz update hoga: kitna gaya, kitna bacha, kitna lana hai.",
    ]
    lines += goal_lines
    return "\n".join(lines), m
