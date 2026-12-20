"""Main agent: script -> Gemini voice -> vertical video -> YouTube upload -> views analysis.
Roz chalane ke liye: python agent.py  |  sirf test (bina upload): python agent.py --dry-run --count 1
Chat me '---' bhejoge to main (agent) yahi run karke agle din ke 3 Shorts schedule/upload kar dunga.
"""
import argparse
import json
import os
import random
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gemini_client
import video_maker
import youtube_client

TOPICS = [
    ("tech", "Phone ki battery jaldi khatam hone se bachane wali hidden setting", "tech"),
    ("tech", "WhatsApp ka wo feature jo 90% logon ko pata hi nahi", "tech"),
    ("tech", "Purana phone naya jaisa tez karne ke 3 secret tricks", "tech"),
    ("tech", "Google ke 5 free tools jo students ka kaam asan kar denge", "tech"),
    ("gaming", "BGMI/Free Fire me headshot lagane ka pro secret jo sab chupate hain", "gaming"),
    ("gaming", "Free me premium games khelne ke legal tareeke 2026 me", "gaming"),
    ("gaming", "Gaming phone lene se pehle ye 4 cheezein zaroor check karna", "gaming"),
    ("gaming", "Duniya ke sabse zyada khele jane wale mobile games jo tumne miss kar diye", "gaming"),
    ("ai", "AI se 10 minute me poster/video banane ka free tareeka", "ai"),
    ("ai", "ChatGPT ke wo 5 prompts jo har student ko pata hone chahiye", "ai"),
    ("ai", "Ek AI tool jo photo se video bana deta hai — bina camera ke", "ai"),
    ("tech", "Internet speed double karne wali router setting jo ISP chupata hai", "tech"),
    ("hacker", "Ethical hacker style me apne WiFi ki security kaise check karein — doston ke network par bina permission try mat karna, sirf apne network par", "hacker"),
    ("hacker", "Hacker style me strong password banane ka secret formula jo crack hona mushkil hai", "hacker"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true", help="Upload nahi karega, sirf video+metadata banayega")
    args = ap.parse_args()

    with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)

    today = str(date.today())
    out_dir = os.path.join(HERE, "output", today)
    os.makedirs(out_dir, exist_ok=True)

    rng = random.Random(today)
    topics = TOPICS[:]
    rng.shuffle(topics)
    topics = topics[:args.count]

    creds = None
    if not args.dry_run and youtube_client.has_credentials_file():
        creds = youtube_client.get_credentials()
        print("YouTube login ready hai.")
    elif not args.dry_run:
        print("NOTE: client_secret.json nahi mila — videos upload ke liye ready folder me save honge. SETUP_YOUTUBE_HINGLISH.md dekho.")

    # Trending search: YouTube pe abhi jo top chal raha hai, usi style ke topics pehle rakho
    if creds:
        try:
            trending = youtube_client.get_trending_titles(creds)
            if trending:
                print(f"Trending mila ({len(trending)} titles): {trending[0][1][:60]}...")
                picked = trending[: min(2, args.count)]
                topics = picked + [t for t in topics if t not in picked][: args.count - len(picked)]
        except Exception as e:
            print(f"Trending search fail, evergreen topics chalenge: {str(e)[:120]}")

    results = []
    for i, (theme, topic, category) in enumerate(topics, 1):
        print(f"\n[{i}/{len(topics)}] Topic: {topic}")
        script = gemini_client.generate_script(topic, category)
        print(f"  Title: {script['title']}")
        wav = os.path.join(out_dir, f"video{i}.wav")
        duration = gemini_client.text_to_speech(script["spoken_text"], wav, cfg.get("tts_voice", "Kore"))
        print(f"  Voice ready: {duration:.1f} sec")
        mp4 = os.path.join(out_dir, f"video{i}.mp4")
        video_maker.make_video(wav, script["spoken_text"], script["title"], theme, mp4, duration)
        print(f"  Video ready: {mp4}")

        meta = {
            "title": script["title"],
            "spoken_text": script["spoken_text"],
            "description": script.get("description", ""),
            "hashtags": script.get("hashtags", ["#shorts"]),
            "category_id": script.get("category_id", "28"),
            "theme": theme,
            "duration_sec": round(duration, 1),
            "video_file": mp4,
        }
        url = None
        if creds:
            url = youtube_client.upload_short(creds, mp4, meta["title"], meta["description"],
                                              meta["hashtags"], meta["category_id"])
            print(f"  UPLOADED: {url}")
        meta["youtube_url"] = url
        with open(os.path.join(out_dir, f"video{i}_meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        results.append(meta)

    if creds:
        try:
            report, _ = youtube_client.analysing_report(creds)
            with open(os.path.join(out_dir, "ANALYSIS.md"), "w", encoding="utf-8") as f:
                f.write(report)
            with open(os.path.join(HERE, "GOAL_1M_90DAYS.md"), "w", encoding="utf-8") as f:
                f.write(report)
            print("\nViews analysis report saved: ANALYSIS.md")
        except Exception as e:
            print(f"Analysis me problem: {e}")

    print(f"\nHo gaya. Aaj ke {len(results)} Shorts ready hain: {out_dir}")
    for r in results:
        print(f"- {r['title']}  ->  {r['youtube_url'] or 'local ready (upload pending credentials)'}")


if __name__ == "__main__":
    main()
