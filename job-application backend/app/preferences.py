import re
from flask import Blueprint, jsonify, request
from psycopg.types.json import Jsonb
from .db import get_db
from .taxonomy import CHOICES, OPTIONS

bp = Blueprint("preferences", __name__, url_prefix="/api")

LIST_FIELDS = ["areas", "roleTitles", "levels", "employmentTypes", "industries",
               "targetCompanies", "locations", "workModes", "employerTypes",
               "avoidCompanies", "dealbreakers"]
# Fields where a typed value outside OPTIONS is recorded as a custom option.
TAG_FIELDS = ["areas", "roleTitles", "industries", "targetCompanies", "avoidCompanies", "locations"]

# Single-value settings and their defaults; each has an allowed-value check in validate().
DEFAULTS = {
    "agencyPolicy": "include_notify", "relocation": "no", "fieldWork": False,
    "salaryMin": 0, "salaryCurrency": "TZS", "includeNoSalary": True,
    "applyMode": "ask_whatsapp", "minMatch": 70, "weeklyCap": 10, "alertTiming": "instant",
    "language": "sw", "quietStart": "21:00", "quietEnd": "07:00", "closingSoon": True,
}
CHOICE_FIELDS = ["agencyPolicy", "relocation", "applyMode", "alertTiming", "language"]
NUMBER_CHOICES = {"minMatch": CHOICES["minMatch"], "weeklyCap": CHOICES["weeklyCap"]}
BOOL_FIELDS = ["fieldWork", "includeNoSalary", "closingSoon"]
TIME_FIELDS = ["quietStart", "quietEnd"]
PROJECT_FIELDS = ["id", "name", "description", "websiteUrl", "githubUrl"]
MAX_ITEMS, MAX_TEXT = 50, 120

SCHEMA = """
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id text PRIMARY KEY,
    preferences jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS custom_options (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field text NOT NULL,
    label text NOT NULL,
    normalized text NOT NULL,
    use_count integer NOT NULL DEFAULT 1,
    first_user_id text,
    review_status text NOT NULL DEFAULT 'pending',
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (field, normalized)
);
"""


def current_user_id():
    # Placeholder until real authentication exists.
    return request.headers.get("X-User-Id", "demo-user")[:100]


def empty_preferences():
    data = {field: [] for field in LIST_FIELDS}
    data.update(sectorNotes="", projects=[])
    data.update(DEFAULTS)
    return data


def clean_list(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list")
    seen, out = set(), []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"{field} must contain only text")
        item = " ".join(item.split())
        if not item or item.lower() in seen:
            continue
        if len(item) > MAX_TEXT:
            raise ValueError(f"{field}: '{item[:20]}…' is too long (max {MAX_TEXT} characters)")
        seen.add(item.lower())
        out.append(item)
    if len(out) > MAX_ITEMS:
        raise ValueError(f"{field} has too many items (max {MAX_ITEMS})")
    return out


def validate_settings(payload):
    out = {}
    for field in CHOICE_FIELDS:
        value = payload.get(field, DEFAULTS[field])
        if value not in {c["value"] for c in CHOICES[field]}:
            raise ValueError(f"{field} has an unknown value")
        out[field] = value
    for field, allowed in NUMBER_CHOICES.items():
        value = payload.get(field, DEFAULTS[field])
        if isinstance(value, bool) or value not in allowed:
            raise ValueError(f"{field} must be one of {allowed}")
        out[field] = value
    for field in BOOL_FIELDS:
        value = payload.get(field, DEFAULTS[field])
        if not isinstance(value, bool):
            raise ValueError(f"{field} must be true or false")
        out[field] = value
    for field in TIME_FIELDS:
        value = payload.get(field, DEFAULTS[field])
        if not isinstance(value, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
            raise ValueError(f"{field} must be a time like 21:00")
        out[field] = value
    currency = payload.get("salaryCurrency", DEFAULTS["salaryCurrency"])
    if currency not in CHOICES["salary"]:
        raise ValueError("salaryCurrency must be TZS or USD")
    salary = payload.get("salaryMin", DEFAULTS["salaryMin"])
    if isinstance(salary, bool) or salary not in CHOICES["salary"][currency]:
        raise ValueError("salaryMin is not one of the offered amounts")
    out.update(salaryCurrency=currency, salaryMin=salary)
    return out


def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("Preferences must be an object")
    data = {field: clean_list(payload.get(field, []), field) for field in LIST_FIELDS}
    notes = payload.get("sectorNotes", "")
    if not isinstance(notes, str) or len(notes) > 2000:
        raise ValueError("sectorNotes must be text of at most 2000 characters")
    data["sectorNotes"] = notes.strip()
    projects = payload.get("projects", [])
    if not isinstance(projects, list) or len(projects) > 20:
        raise ValueError("projects must be a list of at most 20 items")
    data.update(validate_settings(payload))
    data["projects"] = []
    for project in projects:
        if not isinstance(project, dict) or not all(isinstance(project.get(k, ""), str) for k in PROJECT_FIELDS):
            raise ValueError("Each project must contain text fields")
        data["projects"].append({k: project.get(k, "").strip()[:2000] for k in PROJECT_FIELDS})
    return data


def record_custom_values(db, user_id, field, values, previous, known_options):
    """Note values the user typed that are not in our lists, so popular ones can be added.

    Values the user already had saved are skipped, so re-saving does not inflate the count.
    """
    known = {option.lower() for option in known_options}
    before = {value.lower() for value in previous}
    for value in values:
        key = value.lower()
        if key in known or key in before:
            continue
        before.add(key)  # count a value once per save even if it appears twice
        db.execute(
            """INSERT INTO custom_options (field, label, normalized, first_user_id)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (field, normalized) DO UPDATE SET use_count = custom_options.use_count + 1""",
            (field, value, key, user_id),
        )


@bp.get("/taxonomy")
def taxonomy():
    return jsonify(OPTIONS)


@bp.get("/preferences")
def read_preferences():
    row = get_db().execute(
        "SELECT preferences, updated_at FROM user_preferences WHERE user_id = %s",
        (current_user_id(),),
    ).fetchone()
    if row is None:
        return jsonify({"preferences": empty_preferences(), "updatedAt": None})
    return jsonify({"preferences": {**empty_preferences(), **row["preferences"]},
                    "updatedAt": row["updated_at"].isoformat()})


@bp.put("/preferences")
def save_preferences():
    try:
        data = validate(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db, user_id = get_db(), current_user_id()
    previous = db.execute("SELECT preferences FROM user_preferences WHERE user_id = %s",
                          (user_id,)).fetchone()
    old = (previous or {}).get("preferences", {})
    row = db.execute(
        """INSERT INTO user_preferences (user_id, preferences) VALUES (%s, %s)
           ON CONFLICT (user_id) DO UPDATE SET preferences = EXCLUDED.preferences, updated_at = now()
           RETURNING updated_at""",
        (user_id, Jsonb(data)),
    ).fetchone()

    # Record newly typed values that are not in our suggestion lists.
    for field in TAG_FIELDS:
        # "Companies to avoid" suggests the same companies as "Target companies".
        record_custom_values(db, user_id, field, data[field], old.get(field, []),
                             OPTIONS.get(field, OPTIONS["targetCompanies"]))
    db.commit()
    return jsonify({"preferences": data, "updatedAt": row["updated_at"].isoformat()})
