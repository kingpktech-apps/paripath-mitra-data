import datetime
import json
import os
import re
import time
import urllib.error
import urllib.request

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY environment variable is not set!")

# Use gemini-3.5-flash-lite as primary model (with safe fallback)
MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
]

LANGUAGES = {
    "mr": "Marathi",
    "hi": "Hindi",
    "en": "English",
    "mr-malvani": "Malvani Dialect (Devanagari)",
    "mr-varhadi": "Varhadi Dialect (Devanagari)",
    "mr-ahirani": "Ahirani Dialect (Devanagari)",
    "gu": "Gujarati",
    "kn": "Kannada",
    "te": "Telugu",
    "ta": "Tamil",
    "bn": "Bengali",
}

OUTPUT_DIR = "data"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def extract_json(text: str) -> dict:
    """Clean markdown fences and parse JSON safely."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def build_prompt(lang_code: str, lang_name: str, date_str: str) -> str:
    return f"""
Generate student-safe daily Indian school assembly (Paripath) content for date {date_str} strictly in {lang_name} (language code: {lang_code}).
Respond ONLY with a valid JSON object matching this exact schema (no markdown, no explanation):
{{
  "date": "{date_str}",
  "language": "{lang_code}",
  "thought": "One inspiring thought of the day with author if known",
  "panchang": {{
    "tithi": "Tithi name",
    "paksha": "Shukla or Krishna Paksha",
    "nakshatra": "Nakshatra name",
    "sunrise": "HH:MM AM",
    "sunset": "HH:MM PM"
  }},
  "onThisDay": [
    {{ "year": "YYYY", "event": "Important historical event on this date" }},
    {{ "year": "YYYY", "event": "Another notable historical event" }}
  ],
  "news": {{
    "local": ["One positive education/community news item"],
    "state": ["One student-safe state news item"],
    "national": ["One student-safe national/science/sports news item"]
  }},
  "quiz": [
    {{
      "question": "General knowledge question 1",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answerIndex": 0
    }},
    {{
      "question": "General knowledge question 2",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answerIndex": 1
    }}
  ],
  "vocab": [
    {{
      "word": "Useful English word",
      "meaning": "Meaning in {lang_name}",
      "example": "Simple example sentence"
    }}
  ],
  "proverb": {{
    "text": "Traditional proverb in {lang_name}",
    "meaning": "Simple meaning in {lang_name}"
  }},
  "healthTip": "One practical daily health tip for school students",
  "envTip": "One practical environment tip for school students",
  "story": {{
    "title": "Short moral story title",
    "content": "Concise engaging moral story in 4-6 sentences for students",
    "moral": "Clear moral takeaway"
  }}
}}
""".strip()


def call_gemini(prompt: str, lang_code: str) -> dict:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json",
        },
    }
    data_bytes = json.dumps(payload).encode("utf-8")

    last_error = None
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body["candidates"][0]["content"]["parts"][0]["text"]
            return extract_json(text)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"Error generating {lang_code}: {model} -> HTTP {e.code}: {err_body}")
            last_error = f"HTTP {e.code}: {err_body}"
        except Exception as e:
            print(f"Error generating {lang_code}: {model} -> {e}")
            last_error = str(e)

    raise RuntimeError(f"All models failed for {lang_code}: {last_error}")


def main():
    ist_now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
    date_str = ist_now.strftime("%Y-%m-%d")

    generated_count = 0
    for lang_code, lang_name in LANGUAGES.items():
        print(f"Generating {lang_code} ({lang_name}) for {date_str}...")
        try:
            prompt = build_prompt(lang_code, lang_name, date_str)
            result = call_gemini(prompt, lang_code)
            out_path = os.path.join(OUTPUT_DIR, f"{lang_code}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            generated_count += 1
            time.sleep(1.5)
        except Exception as e:
            print(f"Skipping {lang_code} due to error: {e}")

    if generated_count == 0:
        raise RuntimeError("No JSON files were generated!")

    print(f"Successfully generated {generated_count}/{len(LANGUAGES)} JSON files for {date_str}.")


if __name__ == "__main__":
    main()
