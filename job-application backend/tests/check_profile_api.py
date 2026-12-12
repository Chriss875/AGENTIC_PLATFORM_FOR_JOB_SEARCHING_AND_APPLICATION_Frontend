"""Smoke test for the profile API. Needs the Flask server running.

    .venv/bin/python tests/check_profile_api.py [base_url]

Uses a throwaway user id and removes everything it created afterwards.
"""
import json, os, sys, urllib.request, urllib.error, uuid
from datetime import date
from dotenv import load_dotenv
import psycopg

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5001") + "/api"
USER = f"test-{uuid.uuid4().hex[:8]}"
TAG = uuid.uuid4().hex[:6]
results = []


def call(method, path, body=None, user=USER, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "X-User-Id": user})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  -> {detail}" if not ok and detail else ""))


# ---- options
s, tax = call("GET", "/taxonomy")
p = tax.get("profile", {})
check("taxonomy has profile lists", s == 200 and all(p.get(k) for k in [
    "educationLevels", "resultsByGroup", "fieldsOfStudy", "institutions", "registrationBodies",
    "skills", "languages", "languageLevels", "licenceClasses", "employmentTypes", "regions"]))
check("education levels run Form IV .. PhD", p["educationLevels"][0]["value"] == "form4" and p["educationLevels"][-1]["value"] == "phd")
check("regions include Outside Tanzania, not 'Anywhere'", "Outside Tanzania" in p["regions"] and "Anywhere in Tanzania" not in p["regions"])

# ---- new user
s, body = call("GET", "/profile")
check("GET /profile (new user) gives empty profile", s == 200 and body["updatedAt"] is None and body["profile"]["education"] == [])

# ---- full round trip
full = {
    "firstName": "Asha", "lastName": "Mushi", "headline": "Accountant", "email": "asha@example.com",
    "whatsapp": "+255712345678", "phone": "", "region": "Arusha", "town": "Njiro", "birthday": "1996-04-02",
    "address": "", "address2": "", "postalCode": "", "jobSearchStatus": "Actively looking",
    "bio": "Bio", "lookingFor": "Finance roles", "linkedInUrl": "https://linkedin.com/in/asha",
    "websiteUrl": "", "githubUrl": "",
    "skills": ["QuickBooks", f"Skill {TAG}"], "licenceClasses": ["B"],
    "experience": [
        {"id": "x1", "role": "Accountant", "company": "CRDB Bank", "area": "Accounting, Audit & Tax",
         "employmentType": "Full-time", "region": "Arusha", "startDate": "2020-01", "endDate": "2022-12",
         "current": False, "description": "Books"},
        {"id": "x2", "role": f"Role {TAG}", "company": f"Company {TAG}", "area": "", "employmentType": "Contract",
         "region": "", "startDate": "2022-06", "endDate": "2023-05", "current": False, "description": ""},
    ],
    "education": [
        {"id": "e1", "level": "form4", "field": "", "institution": "Arusha Secondary", "result": "Division I",
         "status": "completed", "startYear": "2009", "endYear": "2012", "description": ""},
        {"id": "e2", "level": "bachelor", "field": "Accounting", "institution": "Institute of Finance Management (IFM)",
         "result": "Upper second class", "status": "completed", "startYear": "2015", "endYear": "2018", "description": ""},
        {"id": "e3", "level": "master", "field": f"Field {TAG}", "institution": f"Uni {TAG}", "result": "",
         "status": "studying", "startYear": "2024", "endYear": "2027", "description": ""},
    ],
    "registrations": [{"id": "r1", "body": "NBAA (CPA)", "status": "registered", "number": "ACPA 123", "expiry": "2027-12"}],
    "languages": [{"id": "l1", "language": "Kiswahili", "level": "native"}, {"id": "l2", "language": "English", "level": "fluent"}],
    "projects": [{"id": "p1", "name": "Kazi", "description": "d", "websiteUrl": "https://kazi.test", "githubUrl": "https://github.com/a/b"}],
    "extras": {"Volunteering": [{"id": "v1", "title": "Red Cross", "description": "", "url": ""}],
               "Awards": [], "Publications": [], "Patents": []},
}
s, saved = call("PUT", "/profile", full)
check("PUT /profile 200", s == 200, saved)
s, loaded = call("GET", "/profile")
check("saved profile loads back identical", loaded["profile"] == full,
      {k: (loaded["profile"].get(k), full[k]) for k in full if loaded["profile"].get(k) != full[k]})
summary = loaded["summary"]
check("summary: full name", summary["fullName"] == "Asha Mushi")
check("summary: highest COMPLETED education is the bachelor (master still studying)", summary["highestEducationLevel"] == "bachelor")
check("summary: experience counts overlap once (2020-01..2023-05 = 41 months)", summary["experienceMonths"] == 41, summary)

# ---- normalising
for raw, expected in [("0712 345 678", "+255712345678"), ("255754000111", "+255754000111"), ("+44 7911 123456", "+447911123456")]:
    s, b = call("PUT", "/profile", dict(full, whatsapp=raw))
    check(f"WhatsApp '{raw}' stored as {expected}", s == 200 and b["profile"]["whatsapp"] == expected, b)
s, b = call("PUT", "/profile", dict(full, experience=[dict(full["experience"][0], current=True, endDate="2021-01")]))
months_now = (date.today().year * 12 + date.today().month) - (2020 * 12 + 1) + 1
check("current job: end date dropped and counted to this month", s == 200 and b["profile"]["experience"][0]["endDate"] == "" and b["summary"]["experienceMonths"] == months_now, b.get("summary"))
s, b = call("PUT", "/profile", dict(full, skills=["  Excel ", "excel", ""]))
check("skills trimmed and de-duplicated", b["profile"]["skills"] == ["Excel"])
s, b = call("PUT", "/profile", {"firstName": "Only"})
check("missing fields get empty defaults", s == 200 and b["profile"]["education"] == [] and b["profile"]["jobSearchStatus"] == "Not specified")
call("PUT", "/profile", full)

# ---- users are separate
s, b = call("GET", "/profile", user=f"test-other-{TAG}")
check("another user sees none of this profile", b["profile"]["firstName"] == "")

# ---- custom values recorded
db = psycopg.connect(os.environ["DATABASE_URL"])
rows = {(f, l) for f, l in db.execute("select field, label from custom_options where first_user_id=%s", (USER,)).fetchall()}
for field, label in [("profile.skills", f"Skill {TAG}"), ("profile.role", f"Role {TAG}"), ("profile.company", f"Company {TAG}"),
                     ("profile.fieldOfStudy", f"Field {TAG}"), ("profile.institution", f"Uni {TAG}")]:
    check(f"custom {field} recorded", (field, label) in rows)
check("listed values not recorded as custom", not {l for _, l in rows} & {"QuickBooks", "Accountant", "CRDB Bank", "Accounting", "NBAA (CPA)", "Kiswahili"})

# ---- bad input rejected, nothing saved
edu, exp = full["education"][1], full["experience"][0]
bad = {
    "body not an object": {"raw": b"[]"}, "body not JSON": {"raw": b"nope"},
    "bad WhatsApp": {"whatsapp": "12345"}, "bad email": {"email": "asha@"},
    "unknown region": {"region": "Atlantis"}, "unknown job status": {"jobSearchStatus": "Bored"},
    "future birthday": {"birthday": "2999-01-01"}, "bad birthday": {"birthday": "21/05/1998"},
    "bad link": {"linkedInUrl": "linkedin"}, "name too long": {"firstName": "x" * 61},
    "skills not a list": {"skills": "Excel"}, "too many skills": {"skills": [f"s{i}" for i in range(31)]},
    "unknown licence class": {"licenceClasses": ["Z"]},
    "education not a list": {"education": {}},
    "unknown education level": {"education": [dict(edu, level="genius")]},
    "result wrong for level": {"education": [dict(edu, level="form4", result="First class")]},
    "end year before start": {"education": [dict(edu, startYear="2018", endYear="2015")]},
    "bad year": {"education": [dict(edu, startYear="18")]},
    "unknown education status": {"education": [dict(edu, status="dropped")]},
    "duplicate entry ids": {"education": [edu, edu]},
    "entry without id": {"education": [dict(edu, id="")]},
    "too many entries": {"languages": [{"id": str(i), "language": "English", "level": "basic"} for i in range(21)]},
    "end month before start": {"experience": [dict(exp, startDate="2022-01", endDate="2021-01")]},
    "bad month": {"experience": [dict(exp, startDate="2022-13")]},
    "current not boolean": {"experience": [dict(exp, current="yes")]},
    "unknown employment type": {"experience": [dict(exp, employmentType="Slave")]},
    "unknown registration status": {"registrations": [dict(full["registrations"][0], status="maybe")]},
    "unknown language level": {"languages": [{"id": "l", "language": "English", "level": "expert"}]},
    "bad project link": {"projects": [dict(full["projects"][0], websiteUrl="kazi")]},
    "extras not an object": {"extras": []},
}
before = call("GET", "/profile")[1]["profile"]
for name, change in bad.items():
    s, b = call("PUT", "/profile", raw=change["raw"]) if "raw" in change else call("PUT", "/profile", dict(full, **change))
    check(f"rejects: {name}", s == 400 and bool(b and b.get("error")), (s, b))
check("rejected requests saved nothing", call("GET", "/profile")[1]["profile"] == before)

# ---- clean up
db.execute("delete from user_profiles where user_id = %s", (USER,))
db.execute("delete from custom_options where first_user_id = %s", (USER,))
db.commit()
left = db.execute("select count(*) from user_profiles where user_id = %s", (USER,)).fetchone()[0]
check("test data cleaned up", left == 0)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
