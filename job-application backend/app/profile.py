"""Profile API: what a person has (education, experience, registrations, skills...).

Same pattern as preferences: one JSONB row per user, validated before it is saved.
"""
import re
from datetime import date

from flask import Blueprint, jsonify, request
from psycopg.types.json import Jsonb

from .db import get_db
from .preferences import current_user_id, record_custom_values
from .taxonomy import OPTIONS

bp = Blueprint("profile", __name__, url_prefix="/api")
P = OPTIONS["profile"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id text PRIMARY KEY,
    profile jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
"""

# Plain text fields and their maximum length.
TEXT_FIELDS = {
    "firstName": 60, "lastName": 60, "headline": 200, "email": 200, "phone": 30,
    "town": 100, "address": 200, "address2": 200, "postalCode": 20,
    "bio": 5000, "lookingFor": 5000,
}
URL_FIELDS = ["linkedInUrl", "websiteUrl", "githubUrl"]
EXTRA_SECTIONS = ["Volunteering", "Awards", "Publications", "Patents"]
MAX_ENTRIES, MAX_SKILLS = 20, 30

LEVELS = {level["value"]: level for level in P["educationLevels"]}
LEVEL_RANK = {level["value"]: rank for rank, level in enumerate(P["educationLevels"])}
CODES = lambda key: {choice["value"] for choice in P[key]}  # noqa: E731


def empty_profile():
    data = {field: "" for field in [*TEXT_FIELDS, *URL_FIELDS, "whatsapp", "region", "birthday"]}
    data.update(jobSearchStatus="Not specified", skills=[], licenceClasses=[], experience=[],
                 education=[], registrations=[], languages=[], projects=[],
                 extras={section: [] for section in EXTRA_SECTIONS})
    return data


# ---- small checks ---------------------------------------------------------------

def text(value, name, limit):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be text")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{name} is too long (max {limit} characters)")
    return value


def choice(value, name, allowed):
    value = text(value, name, 200)
    if value and value not in allowed:
        raise ValueError(f"{name} has an unknown value")
    return value


def url(value, name):
    value = text(value, name, 2048)
    if value and not re.fullmatch(r"https?://\S+\.\S+", value):
        raise ValueError(f"{name} must be a full http:// or https:// link")
    return value


def month(value, name):
    value = text(value, name, 7)
    if value and not re.fullmatch(r"(19[5-9]\d|20[0-4]\d)-(0[1-9]|1[0-2])", value):
        raise ValueError(f"{name} must be a month like 2024-03")
    return value


def year(value, name):
    if value in (None, ""):
        return ""
    value = str(value).strip()
    if not re.fullmatch(r"19[5-9]\d|20[0-4]\d", value):
        raise ValueError(f"{name} must be a year between 1950 and 2049")
    return value


def whatsapp_number(value):
    """Accept 0712 345 678, 255712345678 or +255712345678 and store +255712345678."""
    value = re.sub(r"[\s\-()]", "", text(value, "WhatsApp number", 30))
    if not value:
        return ""
    if re.fullmatch(r"0[67]\d{8}", value):
        value = "+255" + value[1:]
    elif re.fullmatch(r"255\d{9}", value):
        value = "+" + value
    if not re.fullmatch(r"\+\d{9,15}", value):
        raise ValueError("WhatsApp number must look like +255712345678")
    return value


def entries(payload, name, clean_one):
    items = payload.get(name, [])
    if not isinstance(items, list) or len(items) > MAX_ENTRIES:
        raise ValueError(f"{name} must be a list of at most {MAX_ENTRIES} entries")
    out, ids = [], set()
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{name} entry {index} must be an object")
        entry_id = text(item.get("id"), f"{name} id", 64)
        if not entry_id or entry_id in ids:
            raise ValueError(f"{name} entry {index} needs a unique id")
        ids.add(entry_id)
        out.append({"id": entry_id, **clean_one(item, f"{name} entry {index}")})
    return out


def text_list(value, name, limit, max_items):
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    seen, out = set(), []
    for item in value:
        item = " ".join(text(item, name, limit).split())
        if item and item.lower() not in seen:
            seen.add(item.lower())
            out.append(item)
    if len(out) > max_items:
        raise ValueError(f"{name} has too many items (max {max_items})")
    return out


# ---- one entry of each kind -------------------------------------------------------

def clean_experience(item, where):
    current = item.get("current", False)
    if not isinstance(current, bool):
        raise ValueError(f"{where}: current must be true or false")
    entry = {
        "role": text(item.get("role"), f"{where} role", 120),
        "company": text(item.get("company"), f"{where} company", 120),
        "area": text(item.get("area"), f"{where} job function", 120),
        "employmentType": choice(item.get("employmentType"), f"{where} employment type", P["employmentTypes"]),
        "region": choice(item.get("region"), f"{where} region", P["regions"]),
        "startDate": month(item.get("startDate"), f"{where} start date"),
        "endDate": "" if current else month(item.get("endDate"), f"{where} end date"),
        "current": current,
        "description": text(item.get("description"), f"{where} description", 5000),
    }
    if entry["startDate"] and entry["endDate"] and entry["endDate"] < entry["startDate"]:
        raise ValueError(f"{where}: end date is before start date")
    return entry


def clean_education(item, where):
    level = choice(item.get("level"), f"{where} level", LEVELS)
    results = P["resultsByGroup"][LEVELS[level]["group"]] if level else []
    entry = {
        "level": level,
        "field": text(item.get("field"), f"{where} field of study", 120),
        "institution": text(item.get("institution"), f"{where} institution", 160),
        "result": choice(item.get("result"), f"{where} result", results),
        "status": choice(item.get("status") or "completed", f"{where} status", CODES("educationStatus")),
        "startYear": year(item.get("startYear"), f"{where} start year"),
        "endYear": year(item.get("endYear"), f"{where} end year"),
        "description": text(item.get("description"), f"{where} description", 2000),
    }
    if entry["startYear"] and entry["endYear"] and entry["endYear"] < entry["startYear"]:
        raise ValueError(f"{where}: end year is before start year")
    return entry


def clean_registration(item, where):
    return {
        "body": text(item.get("body"), f"{where} body", 120),
        "status": choice(item.get("status") or "registered", f"{where} status", CODES("registrationStatus")),
        "number": text(item.get("number"), f"{where} registration number", 60),
        "expiry": month(item.get("expiry"), f"{where} expiry"),
    }


def clean_language(item, where):
    return {
        "language": text(item.get("language"), f"{where} language", 60),
        "level": choice(item.get("level"), f"{where} level", CODES("languageLevels")),
    }


def clean_project(item, where):
    return {
        "name": text(item.get("name"), f"{where} name", 200),
        "description": text(item.get("description"), f"{where} description", 2000),
        "websiteUrl": url(item.get("websiteUrl"), f"{where} website link"),
        "githubUrl": url(item.get("githubUrl"), f"{where} GitHub link"),
    }


def clean_extra(item, where):
    return {
        "title": text(item.get("title"), f"{where} title", 200),
        "description": text(item.get("description"), f"{where} description", 2000),
        "url": url(item.get("url"), f"{where} link"),
    }


# ---- whole profile ------------------------------------------------------------------

def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("Profile must be an object")
    data = {name: text(payload.get(name), name, limit) for name, limit in TEXT_FIELDS.items()}
    data.update({name: url(payload.get(name), name) for name in URL_FIELDS})
    if data["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
        raise ValueError("Email address is not valid")
    data["whatsapp"] = whatsapp_number(payload.get("whatsapp"))
    data["region"] = choice(payload.get("region"), "region", P["regions"])
    data["jobSearchStatus"] = choice(payload.get("jobSearchStatus") or "Not specified",
                                     "job search status", P["jobSearchStatus"])
    birthday = text(payload.get("birthday"), "birthday", 10)
    if birthday:
        try:
            born = date.fromisoformat(birthday)
        except ValueError:
            raise ValueError("Birthday must be a date like 1998-05-21") from None
        if not date(1930, 1, 1) <= born <= date.today():
            raise ValueError("Birthday is out of range")
    data["birthday"] = birthday

    data["skills"] = text_list(payload.get("skills", []), "skills", 80, MAX_SKILLS)
    classes = text_list(payload.get("licenceClasses", []), "licence classes", 5, 10)
    if not set(classes) <= CODES("licenceClasses"):
        raise ValueError("licence classes has an unknown value")
    data["licenceClasses"] = classes

    data["experience"] = entries(payload, "experience", clean_experience)
    data["education"] = entries(payload, "education", clean_education)
    data["registrations"] = entries(payload, "registrations", clean_registration)
    data["languages"] = entries(payload, "languages", clean_language)
    data["projects"] = entries(payload, "projects", clean_project)

    extras = payload.get("extras", {})
    if not isinstance(extras, dict):
        raise ValueError("extras must be an object")
    data["extras"] = {section: entries(extras, section, clean_extra) for section in EXTRA_SECTIONS}
    return data


def summarize(profile):
    """Facts worked out from the profile: used by the page now and by job matching later."""
    completed = [e for e in profile["education"] if e["level"] and e["status"] == "completed"]
    highest = max(completed, key=lambda e: LEVEL_RANK[e["level"]], default=None)

    # Total experience in months, counting overlapping jobs only once.
    today = date.today()
    periods = []
    for job in profile["experience"]:
        if not job["startDate"]:
            continue
        end = f"{today.year}-{today.month:02d}" if job["current"] else job["endDate"]
        if not end:
            continue
        start_y, start_m = map(int, job["startDate"].split("-"))
        end_y, end_m = map(int, end.split("-"))
        periods.append((start_y * 12 + start_m - 1, end_y * 12 + end_m))
    months, covered_until = 0, None
    for start, end in sorted(periods):
        if covered_until is not None:
            start = max(start, covered_until)
        if end > start:
            months += end - start
            covered_until = end if covered_until is None else max(covered_until, end)

    return {
        "fullName": " ".join(part for part in [profile["firstName"], profile["lastName"]] if part),
        "highestEducation": LEVELS[highest["level"]]["label"] if highest else "",
        "highestEducationLevel": highest["level"] if highest else "",
        "experienceMonths": months,
        "experienceYears": round(months / 12, 1),
    }


def respond(profile, updated_at):
    return jsonify({"profile": profile, "summary": summarize(profile),
                    "updatedAt": updated_at.isoformat() if updated_at else None})


@bp.get("/profile")
def read_profile():
    row = get_db().execute("SELECT profile, updated_at FROM user_profiles WHERE user_id = %s",
                           (current_user_id(),)).fetchone()
    if row is None:
        return respond(empty_profile(), None)
    return respond({**empty_profile(), **row["profile"]}, row["updated_at"])


@bp.put("/profile")
def save_profile():
    try:
        data = validate(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db, user_id = get_db(), current_user_id()
    previous = db.execute("SELECT profile FROM user_profiles WHERE user_id = %s", (user_id,)).fetchone()
    old = {**empty_profile(), **(previous["profile"] if previous else {})}
    row = db.execute(
        """INSERT INTO user_profiles (user_id, profile) VALUES (%s, %s)
           ON CONFLICT (user_id) DO UPDATE SET profile = EXCLUDED.profile, updated_at = now()
           RETURNING updated_at""",
        (user_id, Jsonb(data)),
    ).fetchone()

    # Record typed values that are not in our lists (field names start with "profile.").
    def values(section, key, source):
        return [entry[key] for entry in source[section] if entry[key]]
    custom = [
        ("profile.skills", data["skills"], old["skills"], P["skills"]),
        ("profile.fieldOfStudy", values("education", "field", data), values("education", "field", old), P["fieldsOfStudy"]),
        ("profile.institution", values("education", "institution", data), values("education", "institution", old), P["institutions"]),
        ("profile.role", values("experience", "role", data), values("experience", "role", old), OPTIONS["roleTitles"]),
        ("profile.company", values("experience", "company", data), values("experience", "company", old), OPTIONS["targetCompanies"]),
        ("profile.registrationBody", values("registrations", "body", data), values("registrations", "body", old), P["registrationBodies"]),
        ("profile.language", values("languages", "language", data), values("languages", "language", old), P["languages"]),
    ]
    for field, new_values, old_values, known in custom:
        record_custom_values(db, user_id, field, new_values, old_values, known)
    db.commit()
    return respond(data, row["updated_at"])
