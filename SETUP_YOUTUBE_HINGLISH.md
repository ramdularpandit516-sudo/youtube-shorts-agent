# YouTube Auto-Upload — Sirf Ek Baar Ka Setup (10 minute)

Agent tabhi tumhare channel pe upload karega jab ye ho jayega. Ye Google ki security hai — koi bhi agent bina tumhare login ke upload nahi kar sakta. Password main kabhi nahi mangunga, login tumhare apne browser me hoga.

## Steps

1. https://console.cloud.google.com kholo (wahi Gmail jo YouTube channel ka hai, usi se login).
2. Upar **Select a project → New Project** → naam do `youtube-shorts-agent` → **Create**.
3. Left menu **APIs & Services → Library** → search **YouTube Data API v3** → **Enable**.
4. Phir search **YouTube Analytics API** → **Enable**.
5. **APIs & Services → OAuth consent screen** → User type **External** → app naam `ShortsAgent`, support email tumhara → **Save**.
   - Test users me **apna hi Gmail add karo** (warna login nahi hoga).
6. **APIs & Services → Credentials → Create Credentials → OAuth client ID** → Application type **Desktop app** → **Create**.
7. Right side download icon se JSON download karo. Us file ko is folder me daalo aur naam rakho:
   `youtube-shorts-agent\client_secret.json`
8. Bas. Ab pehli baar agent chalega to browser khulega — apne channel wala Gmail select karke **Allow** kar dena. Uske baad `token.json` auto ban jayega, phir roz bina login ke upload hoga.

## Limit yaad rakho (free)
YouTube Data API free quota me roz lagbhag 6 uploads milte hain. Hamara plan 3/day hai, safe hai.

## Roz ka use
- **Is chat me `---` bhej do** → main agent run karke agle din ke 3 Shorts bana/upload kar dunga.
- Ya Windows Task Scheduler se `run_agent.bat` roz subah 9 baje auto chalega (agent me instruction hai).
- Har run ke baad `output\<date>\ANALYSIS.md` me views ka analysis milega: retention, likes, subs — aur next video me kya badalna hai.
