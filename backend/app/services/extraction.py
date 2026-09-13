"""AI-assisted reading of uploaded medical reports, using Gemini.

Gemini's multimodal models can read a PDF or image directly - no separate OCR
step needed. We hand it the raw file bytes and ask for structured JSON back.
This never writes to a patient's medical record by itself: it only produces a
*suggestion* that a human (hospital staff) reviews before it becomes a real
Encounter (see routers/hospital.py's create_visit).

The model-selection retry logic here (`call_gemini`) is shared with
services/rag.py, since Google renames/retires model ids frequently and both
callers need the same resilience.
"""

import json
import re

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import SystemSetting

GEMINI_SETTING_KEY = "gemini_api_key"

# Tried in order; Google renames/retires model ids frequently, so we don't hardcode
# a single one and fail hard when it goes stale. "gemini-flash-latest" is Google's
# own rolling alias for "whatever their current default flash model is" - it should
# survive future renames on its own. If even that's gone, we ask the API what it
# actually has right now and try those one by one too.
MODEL_CANDIDATES = [
    "gemini-flash-latest",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]

EXTRACTION_PROMPT = """You are reading a medical report document (lab report, \
diagnostic result, prescription, or doctor's notes). Extract the following as \
strict JSON with exactly these keys, no other text before or after:

{
  "diagnosis": "short diagnosis or condition name, or empty string if none is stated",
  "medications": [{"name": "...", "dose": "...", "frequency": "..."}],
  "summary": "one or two plain-English sentences summarizing the key finding(s)",
  "labValues": [{"name": "...", "value": 0, "value2": null, "unit": "..."}],
  "confidence": {
    "diagnosis": "High, Medium, or Low - how certain you are this diagnosis is stated (not inferred) in the document",
    "medications": "High, Medium, or Low - how certain you are the medication names/doses are stated exactly as written",
    "dates": "High, Medium, or Low - how certain you are any dates in the summary are correct"
  }
}

For "labValues", extract only these recognized measurements when the document \
states an actual number for them - "name" must be exactly one of: \
"Blood Pressure", "Fasting Glucose", "Postprandial Glucose", "Random Glucose", \
"HbA1c", "Total Cholesterol", "Weight", "Heart Rate". Use "value2" only for \
Blood Pressure (the diastolic number; "value" is the systolic number) and \
leave it null for every other name. Do not include an entry for a measurement \
that is only described qualitatively (e.g. "elevated cholesterol") without an \
actual number in the document - omit it entirely rather than guessing a value.

If a field cannot be determined from the document, use an empty string or empty \
list rather than guessing. Do not invent a diagnosis, medication, or lab value \
that isn't actually written in the document. Use "Low" confidence rather than \
omitting a field when the document is unclear, blurry, or ambiguous - never \
report High confidence for something you had to guess at."""


def get_gemini_api_key(db: Session) -> str | None:
    """DB-stored key (set via Admin > Settings) always wins over the .env fallback,
    so an admin can rotate an expired key without touching the server config."""
    row = db.get(SystemSetting, GEMINI_SETTING_KEY)
    if row and row.value.strip():
        return row.value.strip()
    return settings.gemini_api_key.strip() or None


def mask_key(key: str) -> str:
    if len(key) <= 8:
        return "•" * len(key)
    return f"{key[:6]}...{key[-4:]}"


def parse_json_response(text: str) -> dict:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def _discover_fallback_models(genai) -> list[str]:
    """Last resort: ask the API which models it actually has right now, in case
    every hardcoded candidate above has since been retired. Prefers plain "flash"
    names over preview/image/tts variants, which are less likely to be suited to
    this text-extraction task."""
    try:
        names = [
            m.name.removeprefix("models/")
            for m in genai.list_models()
            if "generateContent" in getattr(m, "supported_generation_methods", []) and "flash" in m.name
        ]
    except Exception:
        return []
    preferred = [n for n in names if not any(x in n for x in ("preview", "image", "tts", "lite"))]
    return preferred + [n for n in names if n not in preferred]


def call_gemini(parts: list, api_key: str) -> tuple[object | None, str | None]:
    """Shared model-resolution + retry core. `parts` is whatever you'd pass to
    GenerativeModel.generate_content (text, or a mix of text and an inline file
    dict). Returns (response, None) on success, or (None, user_facing_error)."""
    try:
        import google.generativeai as genai
    except ImportError:
        return None, "The google-generativeai package isn't installed on the server."

    genai.configure(api_key=api_key)

    candidates = list(MODEL_CANDIDATES)
    response = None
    last_error = None
    quota_hit_count = 0
    not_found_count = 0
    tried_dynamic_lookup = False

    while candidates or not tried_dynamic_lookup:
        if not candidates:
            tried_dynamic_lookup = True
            candidates = _discover_fallback_models(genai)
            if not candidates:
                break

        model_name = candidates.pop(0)
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(parts)
            break
        except Exception as exc:
            message = str(exc)
            if "API_KEY_INVALID" in message or "API key not valid" in message:
                return None, "The Gemini API key is invalid. Ask an admin to update it in Admin > Settings."
            last_error = message
            # Quotas and model availability are per-model, not per-key, so a limit
            # or a missing model on one candidate doesn't mean the others are
            # unavailable too - keep trying the rest before giving up.
            if "quota" in message.lower() or "429" in message:
                quota_hit_count += 1
                continue
            if "404" in message or "not found" in message.lower():
                not_found_count += 1
                continue
            return None, f"AI request failed: {message[:200]}"

    if response is None:
        if quota_hit_count and not not_found_count:
            return None, (
                "Every available Gemini model rejected the request with a rate/quota error "
                "(this can mean the free tier has no quota for this project yet, not just that "
                "it's been used up). Check your key's quota at aistudio.google.com/app/apikey, "
                "or wait a minute and try again."
            )
        return None, f"No working Gemini model could be found for this API key. Last error: {(last_error or 'unknown')[:200]}"

    return response, None


_VALID_CONFIDENCE = {"High", "Medium", "Low"}


def _clean_confidence(raw: dict | None) -> dict[str, str]:
    """Normalizes whatever the model returned for `confidence` into a dict with
    only the three known keys and only valid values - anything else (missing,
    misspelled, or a value outside High/Medium/Low) becomes "Low" rather than
    silently passing through the model's freeform text, since an unrecognized
    confidence value would be misleading if shown to a clinician as-is."""
    raw = raw or {}
    return {
        field: raw.get(field) if raw.get(field) in _VALID_CONFIDENCE else "Low"
        for field in ("diagnosis", "medications", "dates")
    }


def analyze_report(file_bytes: bytes, content_type: str, api_key: str) -> dict:
    """Returns {diagnosis, medications: [str "name|dose|frequency"], summary,
    confidence: {diagnosis, medications, dates}, error}.
    `error` is None on success; on any failure the other fields are empty and
    `error` holds a short, user-facing reason (bad key, quota, unreadable file, etc.)."""
    response, error = call_gemini([{"mime_type": content_type, "data": file_bytes}, EXTRACTION_PROMPT], api_key)
    if error:
        return _failure(error)

    try:
        data = parse_json_response(response.text)
    except json.JSONDecodeError:
        return _failure("The AI response wasn't valid JSON - the document may be unclear or unsupported.")

    medications = data.get("medications") or []
    med_lines = []
    for med in medications:
        if isinstance(med, dict):
            med_lines.append(
                f"{med.get('name', '').strip()} | {med.get('dose', '').strip()} | {med.get('frequency', '').strip()}"
            )
    return {
        "diagnosis": (data.get("diagnosis") or "").strip(),
        "medications": "\n".join(med_lines),
        "summary": (data.get("summary") or "").strip(),
        "confidence": _clean_confidence(data.get("confidence")),
        "lab_values": _clean_lab_values(data.get("labValues")),
        "error": None,
    }


_RECOGNIZED_LAB_NAMES = {
    "Blood Pressure", "Fasting Glucose", "Postprandial Glucose", "Random Glucose",
    "HbA1c", "Total Cholesterol", "Weight", "Heart Rate",
}


def _clean_lab_values(raw: list | None) -> list[dict]:
    """Keeps only entries with a recognized name and a genuinely numeric
    value - anything else (an unrecognized name, a missing/non-numeric value)
    is dropped rather than passed through, since this feeds trend charts that
    must never plot a fabricated or misread number."""
    cleaned = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if name not in _RECOGNIZED_LAB_NAMES:
            continue
        try:
            value = float(item.get("value"))
        except (TypeError, ValueError):
            continue
        value2 = None
        if name == "Blood Pressure":
            try:
                value2 = float(item.get("value2"))
            except (TypeError, ValueError):
                continue
        cleaned.append({"name": name, "value": value, "value2": value2, "unit": item.get("unit") or ""})
    return cleaned


def _failure(message: str) -> dict:
    return {"diagnosis": "", "medications": "", "summary": "", "confidence": None, "lab_values": None, "error": message}
