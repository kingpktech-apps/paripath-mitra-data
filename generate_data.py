import os
import json
import datetime
import urllib.request
import urllib.error

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable is missing!")

# उपलब्ध असलेले Gemini मॉडेल आपोआप शोधणे (404 एरर टाळण्यासाठी)
def get_available_model():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        models = [
            m["name"].replace("models/", "")
            for m in data.get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]
        print("Available models:", models)
        # प्राधान्याने flash मॉडेल निवडणे
        for preferred in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
            if preferred in models:
                return preferred
        for m in models:
            if "flash" in m.lower() and "gemini" in m.lower():
                return m
        for m in models:
            if "gemini" in m.lower():
                return m
        return "gemini-2.0-flash"

MODEL_NAME = get_available_model()
print(f"Using Gemini model: {MODEL_NAME}")

# IST तारीख (UTC + 5:30)
ist_now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
today_str = ist_now.strftime("%Y-%m-%d")

LANGUAGES = {
    "mr": ("Marathi", "Standard respectful Marathi in Devanagari script"),
    "hi": ("Hindi", "Standard respectful Hindi in Devanagari script"),
    "en": ("English", "Clear student-friendly English"),
    "mr-malvani": ("Malvani Dialect (Devanagari)", "Authentic Konkani/Malvani dialect (e.g., आसा, ना, करूचा, तुमका, आमका, सांगताय) in Devanagari for thought, proverb, health tip, and moral story; factual panchang/news/quiz in clear standard Marathi"),
    "mr-varhadi": ("Varhadi Dialect (Devanagari)", "Authentic Vidarbha Varhadi dialect (e.g., हाय, आहे जी, केलं वं, समदं, लेकरं, इचार) in Devanagari for thought, proverb, health tip, and moral story; factual panchang/news/quiz in clear standard Marathi"),
    "mr-ahirani": ("Ahirani Dialect (Devanagari)", "Authentic Khandeshi Ahirani dialect (e.g., शे, आवस, कराले, मले, तुले, भाऊ, आईना) in Devanagari for thought, proverb, health tip, and moral story; factual panchang/news/quiz in clear standard Marathi"),
    "gu": ("Gujarati", "100% pure Gujarati in Gujarati script. Zero Marathi words."),
    "kn": ("Kannada", "100% pure Kannada in Kannada script. Zero Marathi words."),
    "te": ("Telugu", "100% pure Telugu in Telugu script. Zero Marathi words."),
    "ta": ("Tamil", "100% pure Tamil in Tamil script. Zero Marathi words."),
    "bn": ("Bengali", "100% pure Bengali in Bengali script. Zero Marathi words.")
}

def call_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent?key={API_KEY}"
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
    with urllib.request.urlopen(req, timeout=60) as resp:
        res_data = json.loads(resp.read().decode("utf-8"))
        text = res_data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)

os.makedirs("data", exist_ok=True)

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
        data = call_gemini(prompt)
        with open(f"data/{code}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Saved data/{code}.json")
    except Exception as e:
        print(f"Error generating {code}: {e}")
