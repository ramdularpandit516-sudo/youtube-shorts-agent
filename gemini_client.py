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


SCRIPT_MODELS = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-flash-lite-latest"]


def _call_script(payload):
    """Ek model ka free quota khatam ho jaye to agla model try karta hai (429 fallback)."""
    last = None
    for model in SCRIPT_MODELS:
        try:
            return _call(model, payload)
        except Exception as e:
            last = e
            if "HTTP 429" in str(e) or "network retry" in str(e):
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
  "spoken_text": "poori script Hinglish me, 75-95 shabdon ki, natural bolne wali, pehla sentence hook hoga, beech me 2-3 crisp points, end me ek sawal ya follow CTA",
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
    prompt = f"""Tum ek viral YouTube long-video writer ho. Niche: Tech / News / Gaming. Topic: {topic}
Category: {category}

Sirf ek valid JSON object do, koi markdown nahi:
{{
  "title": "max 90 chars scroll-stopping title",
  "description": "3-4 line description, koi fake claim nahi",
  "hashtags": ["#tech", "#gaming", "#shorts"],
  "category_id": "28",
  "scenes": [
    {{"heading": "Scene ka bada heading (max 8 shabda)", "bullets": ["3 chhote points, har ek max 10 shabda"], "spoken_text": "is scene ki boli jane wali script Hinglish me 70-90 shabda, pehle scene ki pehli line zabardast hook hogi"}}
  ]
}}
Rules: exactly 6 scenes do. Har scene me naya point/pattern-break ho taaki viewer bore na ho. Hinglish Roman me likho. Jhoothi news/fake claims mat banao, evergreen useful content do. End wale scene me ek easy sawal poochho comment ke liye."""
    data = _call_script(
        {"contents": [{"parts": [{"text": prompt}]}],
         "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9, "maxOutputTokens": 4096}},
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
