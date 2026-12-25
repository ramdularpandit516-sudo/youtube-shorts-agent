"""Gemini script + TTS client. API key sirf env var GEMINI_API_KEY se aati hai, kabhi print/file me nahi jati."""
import base64
import json
import os
import urllib.error
import urllib.request
import wave

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _headers():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY env var nahi mili. Windows User env var set karo.")
    return {"Content-Type": "application/json", "x-goog-api-key": key}


def _call(model, payload):
    import time
    import requests

    url = f"{API_BASE}/{model}:generateContent"
    last_err = None
    for attempt in range(4):
        try:
            resp = requests.post(url, json=payload, headers=_headers(), timeout=300)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 503) and attempt < 3:
                last_err = f"HTTP {resp.status_code}"
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"Gemini {model} HTTP {resp.status_code}: {resp.text[:500]}")
        except RuntimeError:
            raise
        except Exception as e:  # SSL EOF / timeout jaise transient network errors
            last_err = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Gemini {model} network retry ke baad fail: {last_err}")


SCRIPT_MODELS = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3-flash-preview"]


def _call_script(payload):
    """Ek model ka free quota khatam ho jaye to agla model try karta hai (429 fallback)."""
    last = None
    for model in SCRIPT_MODELS:
        try:
            return _call(model, payload)
        except Exception as e:
            last = e
            if any(x in str(e) for x in ("HTTP 429", "HTTP 503", "HTTP 500", "network retry")):
                print(f"  {model} busy/quota, agla model try: {str(e)[:100]}")
                continue
            raise
    raise RuntimeError(f"Sare script models fail: {last}")


def generate_script(topic, category):
    """Topic par 40-sec Hinglish Shorts script JSON me deta hai."""
    prompt = f"""Tum ek viral YouTube Shorts writer ho. Niche: Tech / News / Gaming.
Topic: {topic}
Category: {category}

Sirf ek valid JSON object do, koi markdown nahi:
{{
  "title": "max 90 chars, curiosity wala scroll-stopping title, # ke bina",
  "hook": "pehle 3 second me bola jane wala one-liner jo roke",
  "spoken_text": "poori script Hinglish me, 75-95 shabdon ki, natural bolne wali, pehla sentence hook hoga, beech me 2-3 crisp points, end me ek easy sawal + ek line subscribe CTA (roz ek kaam ki setting/trick ke liye subscribe karo)",
  "description": "2-3 line description + hashtags",
  "hashtags": ["#shorts", "#tech", "#gaming"],
  "category_id": "28"
}}
Rules: jhoothi breaking news mat banao. Evergreen useful tip/fact do. Hinglish Roman me likho, Devanagari nahi."""
    data = _call_script(
        {"contents": [{"parts": [{"text": prompt}]}],
         "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9}},
    )
    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(text)


def generate_long_script(topic, category):
    """3-4 minute ke long animated video ki script: scenes me banti hui, taaki viewer bore na ho."""
    prompt = f"""Tum Sunil Solves jaisi viral Hindi tech explainer ki script likhte ho — kahani + SAWAAL game format. Niche: Tech / News / Gaming. Topic: {topic}
Category: {category}

Sirf ek valid JSON object do, koi markdown nahi:
{{
  "title": "max 80 chars, pehle 2-3 shabda bada hook",
  "description": "3 line, fake claim nahi, score comment ko bolo",
  "hashtags": ["#techhindi", "#gaming", "#shorts"],
  "category_id": "28",
  "button_text": "ALLOW\\nALWAYS?",
  "scenes": [ "... exactly 7 scene objects. Har scene me ye fields do: heading (max 6 shabda), spoken_text (Hinglish 65-85 shabda), visual (story ya photo ya tasks ya recap), label (story me laal chip pe dikhne wala bada shabda), badge (jaise SAWAAL 1/3, optional), photo_kind (sirf photo scenes me: slowphone ya fastphone ya settings), tasks (sirf tasks scene me 3 items, har item 2-akshar icon + LABEL + badge akshar), cards (sirf aakhiri recap scene me exactly 5 items, har item 2-akshar icon + chhota label)" ]
}}
Flow (yehi order): 1 story cold-open kahani hook + game ghoshna | 2 photo problem wala cinematic scene (photo_kind slowphone) | 3 tasks ek din ka scenario 3 kaam | 4 story X-ray/asli matlab + badge SAWAAL 1/3 | 5 photo result/settings wala cinematic scene (photo_kind fastphone ya settings) + badge SAWAAL 2/3 | 6 story sabse important point + badge SAWAAL 3/3 | 7 recap 5 cards + score 0/1/2/3 ka matlab + comment CTA + verdict.
Rules: Hinglish Roman. Jhoothi khabar mat banao, safe bhasha ('ek case me aisa hua'). Har scene me pattern-break, viewer end tak ruke — isliye sawal pehle, jawab baad me."""
    data = _call_script(
        {"contents": [{"parts": [{"text": prompt}]}],
         "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9, "maxOutputTokens": 6500}},
    )
    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(text)


TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]


def text_to_speech(text, wav_path, voice="Kore"):
    """Gemini TTS se WAV banata hai. Returns duration sec.
    Note: 2.5 wale model ka free quota (10/day) khatam hone par 3.8-flash-tts (WAV output) use hota hai."""
    # IMPORTANT: style instruction text me mat likho — TTS use bol dega (3 sec waste). Sirf script bhejo.
    prompt = text
    last_err = None
    for model in TTS_MODELS:
        try:
            data = _call(
                model,
                {"contents": [{"parts": [{"text": prompt}]}],
                 "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}},
            )
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            raw = base64.b64decode(part["data"])
            if "wav" in part.get("mimeType", ""):
                with open(wav_path, "wb") as f:
                    f.write(raw)
            else:  # PCM 24kHz mono 16-bit -> WAV wrap
                with wave.open(wav_path, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(raw)
            with wave.open(wav_path, "rb") as wf:
                return wf.getnframes() / float(wf.getframerate())
        except Exception as e:
            last_err = e
            print(f"  TTS {model} fail, next try: {str(e)[:160]}")
    raise RuntimeError(f"Sare TTS models fail: {last_err}")
