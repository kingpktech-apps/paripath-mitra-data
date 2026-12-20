import os
import json
import datetime
import urllib.request
import urllib.error

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable is missing!")

# उपलब्ध आणि नवीन मॉडेल्सची प्राधान्य यादी
MODEL_PRIORITY = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
]

# IST तारीख (UTC + 5:30)
ist_now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
today_str = ist_now.strftime("%Y-%m-%d")

LANGUAGES = {
    "mr": ("Marathi", "Standard respectful Marathi in Devanagari script"),
    "hi": ("Hindi", "Standard respectful Hindi in Devanagari script"),
    "en": ("English", "Clear student-friendly English"),
    "mr-malvani": ("Malvani Dialect (Devanagari)", "Write ALL sections (thought, panchang, onThisDay, news, quiz, vocab meanings, proverb, healthTip, envTip, and story) in authentic Konkani/Malvani dialect (e.g., आसा, ना, करूचा, तुमका, आमका, सांगताय, झिला, चेडू, होय, नको, कशाक) in Devanagari script. Avoid standard Marathi sentences."),
    "mr-varhadi": ("Varhadi Dialect (Devanagari)", "Write ALL sections (thought, panchang, onThisDay, news, quiz, vocab meanings, proverb, healthTip, envTip, and story) in authentic Vidarbha Varhadi dialect (e.g., हाय, आहे जी, केलं वं, समदं, लेकरं, इचार, माय, बा, लय, कसं काय, सांगत होतों) in Devanagari script. Avoid standard Marathi sentences."),
    "mr-ahirani": ("Ahirani Dialect (Devanagari)", "Write ALL sections (thought, panchang, onThisDay, news, quiz, vocab meanings, proverb, healthTip, envTip, and story) in authentic Khandeshi Ahirani dialect (e.g., शे, आवस, कराले, मले, तुले, भाऊ, आईना, व्हयं, नको, काय, इचार, पोरं, लय) in Devanagari script. Avoid standard Marathi sentences."),
    "gu": ("Gujarati", "100% pure Gujarati in Gujarati script. Zero Marathi words."),
    "kn": ("Kannada", "100% pure Kannada in Kannada script. Zero Marathi words."),
    "te": ("Telugu", "100% pure Telugu in Telugu script. Zero Marathi words."),
    "ta": ("Tamil", "100% pure Tamil in Tamil script. Zero Marathi words."),
    "bn": ("Bengali", "100% pure Bengali in Bengali script. Zero Marathi words.")
}

def call_gemini(prompt):
    last_error = None
    for model_name in MODEL_PRIORITY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.7
            }
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text), model_name
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            last_error = f"{model_name} -> HTTP {e.code}: {err_body[:200]}"
            continue
        except Exception as e:
            last_error = f"{model_name} -> {e}"
            continue
    raise RuntimeError(last_error)

os.makedirs("data", exist_ok=True)
saved_count = 0

for code, (lang_name, instruction) in LANGUAGES.items():
    print(f"Generating {code} ({lang_name}) for {today_str}...")
    prompt = f"""
Generate a daily school morning assembly (Paripath) in JSON format for date {today_str} (IST).
Language: {lang_name}.
Strict Rule: {instruction}.
Make the GK quiz questions, proverb, and vocabulary fresh, varied, and randomized for school students.

Return ONLY a valid JSON object with these exact keys:
{{
  "date": "{today_str}",
  "language": "{code}",
  "thought": "Thought of the day with author",
  "panchang": {{
    "tithi": "...",
    "paksha": "...",
    "nakshatra": "...",
    "sunrise": "06:55 AM",
    "sunset": "06:00 PM"
  }},
  "onThisDay": [
    {{"year": "...", "event": "..."}}
  ],
  "news": {{
    "local": ["..."],
    "state": ["..."],
    "national": ["..."]
  }},
  "quiz": [
    {{"question": "...", "options": ["A", "B", "C", "D"], "answerIndex": 0}}
  ],
  "vocab": [
    {{"word": "English word", "meaning": "meaning in {lang_name}", "example": "English sentence"}}
  ],
  "proverb": {{"text": "...", "meaning": "..."}},
  "healthTip": "...",
  "envTip": "...",
  "story": {{"title": "...", "content": "...", "moral": "..."}}
}}
"""
    try:
        data, used_model = call_gemini(prompt)
        with open(f"data/{code}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        saved_count += 1
        print(f"Saved data/{code}.json using {used_model}")
    except Exception as e:
        print(f"Error generating {code}: {e}")

if saved_count == 0:
    raise RuntimeError("No JSON files were generated!")
