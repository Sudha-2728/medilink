import random
import re
import string
from datetime import datetime


def generate_ehr_id() -> str:
    year = datetime.now().year
    digits = "".join(random.choices(string.digits, k=6))
    return f"EHR-{year}-{digits}"


def generate_hospital_code(location: str, sequence: int) -> str:
    loc_abbr = re.sub(r"[^A-Za-z]", "", location)[:3].upper() or "GEN"
    return f"HOSP-{loc_abbr}-{sequence:03d}"


def generate_password(length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(random.choices(alphabet, k=length))


def parse_medications(raw: str | None) -> list[dict]:
    if not raw:
        return []
    meds = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        name = parts[0] if len(parts) > 0 else line
        dose = parts[1] if len(parts) > 1 else ""
        frequency = parts[2] if len(parts) > 2 else ""
        meds.append({"name": name, "dose": dose, "frequency": frequency})
    return meds
