# Reference Style Script — "Sunil Solves style" samajh ke banaya gaya template

Reference video: **"Muse AI Mein Ye Button Mat Dabana!" (Sunil Solves, 7:54)**
Frames + transcript analyze karke ye structure nikala hai. Copy nahi karna hai — **isi structure me apni script** banani hai.

## Visual Style (edit)
- Dark navy/purple minimal background, halka music, poora video faceless animation (koi camera/host nahi)
- **Story scenes:** 3D isometric translucent purple blocks sheher, beech me highlighted building (windows jalte-bujhte), upar laal location pin, neeche safed stick character laal circle me — matlab kahani ko shabdon me nahi, **visual me dikhate hain**
- **Task bars:** left chhota icon box → beech me bada label → laambi purple line badhti hai → right app badge circle. Kaam step-by-step build hota dikhta hai
- **Game badge:** upar right corner me permanent `SAWAAL 0/3 → 1/3 → 2/3 → 3/3` — viewer ko score yaad rakhna padta hai, isliye end tak ruka rehta hai
- **Recap cards:** end me 5 numbered purple cards (last laal), upar heading **"SCREENSHOT LE LO"** — ye retention + save/share ka moment hai
- Captions chhote aur clean, text wall kabhi nahi — ek time pe ek hi idea screen pe

## Script Structure (7:54 me yehi flow tha)
1. **Cold-open kahani (0:00-0:39):** ek ajeeb ghatna — "kuch der baad ek anjaan aadmi ghar ke neeche khada tha" → sawal → promise ("aaj iska X-ray karenge") → game announcement (3 sawal, har haan = 1 point, end me score)
2. **Simple farak (0:39):** chatbot vs agent jaise 2-line concept, roz-marra ki analogy se (chabi wala example)
3. **Ek din scenario (1:15):** ek din ki kahani jisme agent kaam karta dikhta hai (task bars: cake dhoondha, restaurant dekha, email bheja)
4. **Usi kahani ka X-ray:** wahi scene dobara, is baar dikhate hain andar kitni personal jankari gayi
5. **Case 1 (asal ghatna):** permission wala button → consequence → dusra paksh (company ka jawab) — fair dono side
6. **Sawaal 1 callback:** "yaad hai shuru me kya bola tha?" — game loop bandhna
7. **Case 2:** "maine mana kiya tha" wala dawa vs company ka ulta jawab → seekh: AI se mat poochho, settings me khud dekho
8. **Sawaal 2**
9. **Case 3:** security kami (researcher) → "darne ki baat nahi, samajhne ki baat hai"
10. **Paisa/privacy:** free kyun hai, paid kitna, training switch kahan hai, purana jurmana context
11. **Sawaal 3 (OTP wala)** → score promise
12. **Platform politics:** WhatsApp pe choice kyun kam hui
13. **5 switch recap cards:** screenshot le lo + "sabse pehle phone chalane wale ko bhej do" (share prompt)
14. **Score reveal:** 0 = chabi tumhare haath me / 1-2 = kuch kamre khule / 3 = poora ghar khula
15. **Verdict + comment CTA:** bas apna score likho `0 1 2 3` + next video ka tease + channel naam

## Hamara template is channel ke liye
Har long video isi 15-step flow me hoga, topic tech/gaming/AI se:
`kahani hook (visual story scene) → concept 2-line → scenario (task bars) → X-ray/sawal → case 1 → sawal → case 2 → sawal → recap 5 cards → score reveal → comment CTA`
- Visuals: `story_maker.py` (story / tasks / recap templates, SAWAAL badge)
- Voice: Gemini TTS Kore, bina instruction leak kiye (sirf script)
- Thumbnail: bada 2-line text (white + yellow box) + bada laal button + robot/character
- Music: halka copyright-free beat (0.07 volume)

## Is reference se 1 line me seekh
**Text nahi dikhate, kahani dikhate hain. Game badge viewer ko end tak baandh deta hai. End ke 5 cards screenshot/share karwate hain.**
