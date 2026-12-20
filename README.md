# YouTube Shorts Auto Agent (Tech / News / Gaming)

Faceless Shorts ke liye poora free automation agent:

- **Script:** Gemini se roz naye topics par Hinglish script (hook pehle 3 sec me)
- **Voice:** Gemini TTS, Kore voice
- **Video:** vertical 1080x1920, animated background, karaoke-style captions, title
- **Upload:** YouTube Data API se seedha public Shorts (AI-disclosure ke saath)
- **Analysis:** YouTube Analytics se pichhle 28 din ka report — retention, likes, subs — aur next video ke liye diagnosis tips
- **Schedule:** roz 3 Shorts; Windows Task Scheduler subah 9 baje auto run, ya chat me trigger

## Setup
`SETUP_YOUTUBE_HINGLISH.md` me 10-minute ka one-time Google Cloud + OAuth setup hai.
Bina `client_secret.json` ke agent videos local `output/<date>/` me ready rakhta hai.

## Run
```
python agent.py                 # 3 videos + upload (agar credentials hain)
python agent.py --dry-run --count 1   # sirf test
```

## Sach note
Koi agent million views guarantee nahi kar sakta. Ye agent consistency + sahi hook/retention analysis deta hai — views wahi se aate hain, dheere dheere data dekh ke improve karke.

Secrets (`client_secret.json`, `token.json`, API keys) is repo me kabhi commit nahi hote — `.gitignore` dekho.
