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
import cinematic_maker
import long_maker
import motion_maker
import pop_maker
import story_maker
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


def _concat_wavs(paths, out_path):
    import wave as wavlib
    frames, params = [], None
    for p in paths:
        with wavlib.open(p, "rb") as wf:
            params = wf.getparams()
            frames.append(wf.readframes(wf.getnframes()))
    with wavlib.open(out_path, "wb") as wf:
        wf.setparams(params)
        for fr in frames:
            wf.writeframes(fr)


def _fmt_ts(sec):
    m, s = divmod(int(sec), 60)
    return f"{m}:{s:02d}"


def run_daily(cfg, creds, topics, out_dir, style_override=None):
    """Naya plan: roz 1 LONG animated video + 1 Short."""
    voice = cfg.get("tts_voice", "Kore")
    long_theme, long_topic, long_cat = topics[0]
    short_theme, short_topic, short_cat = topics[1] if len(topics) > 1 else ("hacker", topics[0][1], topics[0][2])
    results = []

    # ---------- LONG VIDEO ----------
    print(f"\n[LONG] Topic: {long_topic}")
    ls = gemini_client.generate_long_script(long_topic, long_cat)
    print(f"  Title: {ls['title']} | Scenes: {len(ls.get('scenes', []))}")
    scene_wavs, scene_durs = [], []
    for si, scene in enumerate(ls["scenes"], 1):
        wav = os.path.join(out_dir, f"long_scene{si}.wav")
        dur = gemini_client.text_to_speech(scene["spoken_text"], wav, voice)
        scene_wavs.append(wav); scene_durs.append(dur)
        print(f"  Scene {si} voice: {dur:.1f} sec — {scene['heading']}")
    full_wav = os.path.join(out_dir, "long_full.wav")
    _concat_wavs(scene_wavs, full_wav)
    total_dur = sum(scene_durs)
    chapters, acc = [], 0.0
    for si, (scene, dur) in enumerate(zip(ls["scenes"], scene_durs), 1):
        chapters.append(f"{_fmt_ts(acc)} Chapter {si}: {scene['heading']}")
        acc += dur
    long_mp4 = os.path.join(out_dir, "long_video.mp4")
    kws = []
    for sc in ls["scenes"]:
        for b in sc.get("bullets", []):
            for w in b.replace("?", "").split():
                if len(w) > 5 and w.lower() not in [x.lower() for x in kws]:
                    kws.append(w)
    # Roz alag style (repeat kabhi nahi): din ke hisaab se engine rotate hota hai
    _style = style_override if style_override is not None else date.today().timetuple().tm_yday % 3  # 0 cinematic, 1 pop-comic, 2 story
    thumb_path = os.path.join(out_dir, "long_thumbnail.jpg")
    if _style == 1:
        pop_maker.make_pop_video(full_wav, ls["scenes"], scene_durs, ls["title"], long_mp4, total_dur)
        pop_maker.make_thumbnail_pop(ls["title"], thumb_path)
        print(f"  Long POP-COMIC video ready ({total_dur:.0f} sec): {long_mp4}")
    elif _style == 2:
        story_maker.make_story_video(full_wav, ls["scenes"], scene_durs, ls["title"], long_mp4, total_dur)
        story_maker.make_thumbnail_v3(ls["title"], ls.get("button_text", "ALLOW\nALWAYS?"), thumb_path)
        print(f"  Long STORY video ready ({total_dur:.0f} sec): {long_mp4}")
    else:
        cinematic_maker.make_cinematic_video(full_wav, ls["scenes"], scene_durs, ls["title"], long_mp4, total_dur)
        story_maker.make_thumbnail_v3(ls["title"], ls.get("button_text", "ALLOW\nALWAYS?"), thumb_path)
        print(f"  Long CINEMATIC video ready ({total_dur:.0f} sec): {long_mp4}")
    print(f"  Thumbnail ready: {thumb_path}")
    meta = {"kind": "long", "title": ls["title"], "description": ls.get("description", ""),
            "hashtags": ls.get("hashtags", ["#tech"]), "category_id": ls.get("category_id", "28"),
            "theme": long_theme, "duration_sec": round(total_dur, 1), "video_file": long_mp4,
            "chapters": chapters}
    if creds:
        desc = meta["description"] + "\n\n" + "\n".join(chapters)
        meta["youtube_url"] = youtube_client.upload_short(creds, long_mp4, meta["title"], desc,
                                                          meta["hashtags"], meta["category_id"])
        print(f"  UPLOADED LONG: {meta['youtube_url']}")
        try:
            from googleapiclient.discovery import build as _b
            from googleapiclient.http import MediaFileUpload as _MFU
            _b("youtube", "v3", credentials=creds).thumbnails().set(
                videoId=meta["youtube_url"].split("/")[-1],
                media_body=_MFU(thumb_path, mimetype="image/jpeg")).execute()
            print("  THUMBNAIL SET OK")
        except Exception as e:
            print(f"  Thumbnail set fail (video upload ho gaya hai): {str(e)[:150]}")
    else:
        meta["youtube_url"] = None
    with open(os.path.join(out_dir, "long_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    results.append(meta)

    # ---------- SHORT ----------
    print(f"\n[SHORT] Topic: {short_topic} (theme: {short_theme})")
    script = gemini_client.generate_script(short_topic, short_cat)
    print(f"  Title: {script['title']}")
    wav = os.path.join(out_dir, "short.wav")
    duration = gemini_client.text_to_speech(script["spoken_text"], wav, voice)
    print(f"  Voice ready: {duration:.1f} sec")
    mp4 = os.path.join(out_dir, "short.mp4")
    video_maker.make_video(wav, script["spoken_text"], script["title"], short_theme, mp4, duration)
    print(f"  Short ready: {mp4}")
    meta = {"kind": "short", "title": script["title"], "spoken_text": script["spoken_text"],
            "description": script.get("description", ""), "hashtags": script.get("hashtags", ["#shorts"]),
            "category_id": script.get("category_id", "28"), "theme": short_theme,
            "duration_sec": round(duration, 1), "video_file": mp4}
    if creds:
        meta["youtube_url"] = youtube_client.upload_short(creds, mp4, meta["title"], meta["description"],
                                                          meta["hashtags"], meta["category_id"])
        print(f"  UPLOADED SHORT: {meta['youtube_url']}")
    else:
        meta["youtube_url"] = None
    with open(os.path.join(out_dir, "short_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    results.append(meta)

    if creds:
        try:
            report, _ = youtube_client.analysing_report(creds)
            with open(os.path.join(out_dir, "ANALYSIS.md"), "w", encoding="utf-8") as f:
                f.write(report)
            with open(os.path.join(HERE, "GOAL_1M_90DAYS.md"), "w", encoding="utf-8") as f:
                f.write(report)
            print("\nViews analysis + 1M goal tracker updated.")
        except Exception as e:
            print(f"Analysis me problem: {e}")

    print(f"\nHo gaya. Aaj ka plan ready: {out_dir}")
    for r in results:
        print(f"- [{r['kind']}] {r['title']} -> {r['youtube_url'] or 'local ready'}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=3, help="sirf --mode shorts me kitne shorts")
    ap.add_argument("--mode", choices=["daily", "shorts"], default="daily",
                    help="daily = roz 1 long animated video + 1 short (default, naya plan); shorts = purana sirf shorts mode")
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

    # Pichhle topics yaad rakho — wahi topic baar-baar repeat nahi hoga (keyboard 4 din chala tha!)
    _hist_path = os.path.join(HERE, "topic_history.json")
    _hist = []
    if os.path.exists(_hist_path):
        try:
            with open(_hist_path, encoding="utf-8") as f:
                _hist = json.load(f)
        except Exception:
            _hist = []
    _recent_words = set()
    for _t in _hist[-6:]:
        _recent_words.update(w.lower() for w in _t.split() if len(w) > 4)

    # Trending search: YouTube pe abhi jo top chal raha hai, usi style ke topics pehle rakho
    if creds:
        try:
            trending = youtube_client.get_trending_titles(creds)
            fresh = [t for t in trending if len(set(w.lower() for w in t[1].split() if len(w) > 4) & _recent_words) < 3]
            if fresh:
                print(f"Trending mila ({len(fresh)} naye titles, purane repeat filter ke baad): {fresh[0][1][:60]}...")
                trending = fresh
            if trending:
                print(f"Trending mila ({len(trending)} titles): {trending[0][1][:60]}...")
                picked = trending[: min(2, args.count)]
                topics = picked + [t for t in topics if t not in picked][: args.count - len(picked)]
        except Exception as e:
            print(f"Trending search fail, evergreen topics chalenge: {str(e)[:120]}")

    # Aaj ke topics history me daal do (kal inhe repeat nahi karenge)
    try:
        _hist += [t[1] for t in topics[:3]]
        with open(_hist_path, "w", encoding="utf-8") as f:
            json.dump(_hist[-12:], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    if args.mode == "daily":
        run_daily(cfg, creds, topics, out_dir)
        return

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
