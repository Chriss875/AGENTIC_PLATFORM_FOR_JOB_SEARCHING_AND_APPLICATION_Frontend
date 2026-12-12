"""Smoke test for the preferences API. Needs the Flask server running.

    .venv/bin/python tests/check_preferences_api.py [base_url]

Uses a throwaway user id and removes everything it created afterwards.
"""
import json, os, sys, urllib.request, urllib.error, uuid
from dotenv import load_dotenv
import psycopg

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5001") + "/api"
USER = f"test-{uuid.uuid4().hex[:8]}"
TAG = uuid.uuid4().hex[:6]
results = []


def call(method, path, body=None, user=USER, raw=None, origin=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    headers = {"Content-Type": "application/json", "X-User-Id": user}
    if origin:
        headers["Origin"] = origin
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null"), e.headers


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  -> {detail}" if not ok and detail else ""))


# ---- taxonomy
s, tax, _ = call("GET", "/taxonomy")
check("GET /taxonomy returns 200", s == 200)
for key, minimum in [("areas", 30), ("industries", 10), ("locations", 30), ("roleTitles", 150), ("targetCompanies", 200)]:
    check(f"taxonomy.{key} has >= {minimum} items", len(tax.get(key, [])) >= minimum)
check("taxonomy has the NGO area", "NGO, Development & Humanitarian" in tax["areas"])
check("every area has role titles", all(a in tax["roleTitlesByArea"] and tax["roleTitlesByArea"][a] for a in tax["areas"]))
check("alias muuguzi -> Registered Nurse", tax["roleTitleAliases"].get("Registered Nurse") and "muuguzi" in " ".join(tax["roleTitleAliases"]["Registered Nurse"]).lower())
ch = tax["choices"]
for key in ["employerTypes", "applyMode", "alertTiming", "relocation", "minMatch", "weeklyCap"]:
    check(f"choices.{key} present", bool(ch.get(key)))
check("employerTypes has 4 options", len(ch["employerTypes"]) == 4)
check("applyMode mentions Apply button", any("Apply button" in c["label"] for c in ch["applyMode"]))

# ---- new user gets defaults
s, body, _ = call("GET", "/preferences")
check("GET /preferences (new user) 200 with defaults", s == 200 and body["updatedAt"] is None and body["preferences"]["applyMode"] == "ask_whatsapp")

# ---- full round trip of every field
full = {
    "areas": ["Insurance", f"Custom Area {TAG}"], "roleTitles": ["Underwriter", f"Custom Title {TAG}"],
    "levels": ["Mid level"], "employmentTypes": ["Full-time"], "industries": ["Mining"],
    "targetCompanies": ["CRDB Bank", f"Custom Co {TAG}"], "avoidCompanies": ["CRDB Bank", f"Avoid Co {TAG}"],
    "locations": ["Arusha", f"Custom Place {TAG}"], "workModes": ["Hybrid"],
    "employerTypes": [ch["employerTypes"][0]], "dealbreakers": [], "sectorNotes": "  notes here  ",
    "projects": [{"id": "p1", "name": "Kazi", "description": "d", "websiteUrl": "https://x.test", "githubUrl": "https://github.com/a/b"}],
    "agencyPolicy": "include_notify", "relocation": "east_africa", "fieldWork": False,
    "salaryCurrency": "TZS", "salaryMin": 0, "includeNoSalary": True,
    "applyMode": "notify_only", "minMatch": 90, "weeklyCap": 5, "alertTiming": "evening",
    "language": "sw", "quietStart": "20:15", "quietEnd": "06:45", "closingSoon": False,
}
s, saved, _ = call("PUT", "/preferences", full)
check("PUT /preferences 200", s == 200, saved)
s, loaded, _ = call("GET", "/preferences")
got = loaded["preferences"]
expected = dict(full, sectorNotes="notes here")
check("saved data loads back identical (every field)", got == expected,
      {k: (got.get(k), expected[k]) for k in expected if got.get(k) != expected[k]})
check("updatedAt is set", bool(loaded["updatedAt"]))

# ---- overwrite and cleaning
s, _, _ = call("PUT", "/preferences", dict(full, areas=["  Insurance ", "insurance", "", "Banking & Financial Services"]))
s, loaded, _ = call("GET", "/preferences")
check("list cleaning trims and removes duplicates/blanks", loaded["preferences"]["areas"] == ["Insurance", "Banking & Financial Services"])
check("missing fields fall back to defaults", call("PUT", "/preferences", {"areas": ["Insurance"]})[1]["preferences"]["minMatch"] == 70)

# ---- users are separate
other = f"test-other-{TAG}"
s, b, _ = call("GET", "/preferences", user=other)
check("another user sees none of this data", b["preferences"]["areas"] == [])

# ---- custom options recorded (user-typed, not in lists)
dsn = os.environ.get("DATABASE_URL")
db = psycopg.connect(dsn)
rows = dict(db.execute("select label, field from custom_options where first_user_id=%s", (USER,)).fetchall())
check("custom area recorded", rows.get(f"Custom Area {TAG}") == "areas")
check("custom title recorded", rows.get(f"Custom Title {TAG}") == "roleTitles")
check("custom target company recorded", rows.get(f"Custom Co {TAG}") == "targetCompanies")
check("custom avoid company recorded", rows.get(f"Avoid Co {TAG}") == "avoidCompanies")
check("custom region recorded", rows.get(f"Custom Place {TAG}") == "locations")
check("listed values NOT recorded as custom", not {"Insurance", "Underwriter", "Mining", "CRDB Bank", "Arusha"} & set(rows))

# ---- every bad input is rejected with 400 and nothing is saved
bad = {
    "body not an object": ("raw", b"[1,2]"), "body not JSON": ("raw", b"not json"),
    "areas not a list": ("set", {"areas": "Insurance"}), "list with non-text": ("set", {"areas": [1]}),
    "item too long": ("set", {"areas": ["x" * 121]}), "too many items": ("set", {"areas": [str(i) for i in range(51)]}),
    "notes too long": ("set", {"sectorNotes": "x" * 2001}), "notes not text": ("set", {"sectorNotes": 5}),
    "too many projects": ("set", {"projects": [{}] * 21}), "project not an object": ("set", {"projects": ["x"]}),
    "project field not text": ("set", {"projects": [{"name": 5}]}),
    "unknown applyMode": ("set", {"applyMode": "yolo"}), "unknown alertTiming": ("set", {"alertTiming": "never"}),
    "unknown relocation": ("set", {"relocation": "mars"}), "unknown language": ("set", {"language": "fr"}),
    "minMatch not offered": ("set", {"minMatch": 55}), "minMatch is bool": ("set", {"minMatch": True}),
    "weeklyCap not offered": ("set", {"weeklyCap": 999}),
    "closingSoon not bool": ("set", {"closingSoon": "yes"}), "fieldWork not bool": ("set", {"fieldWork": 1}),
    "time out of range": ("set", {"quietStart": "25:00"}), "time malformed": ("set", {"quietEnd": "7am"}),
    "unknown currency": ("set", {"salaryCurrency": "EUR"}), "salary not offered": ("set", {"salaryMin": 333}),
}
before = call("GET", "/preferences")[1]["preferences"]
for name, (kind, payload) in bad.items():
    s, b, _ = call("PUT", "/preferences", raw=payload) if kind == "raw" else call("PUT", "/preferences", dict(full, **payload))
    check(f"rejects: {name}", s == 400 and bool(b.get("error")), (s, b))
check("rejected requests saved nothing", call("GET", "/preferences")[1]["preferences"] == before)

# ---- CORS
s, _, h = call("OPTIONS", "/preferences", origin="http://localhost:3000")
check("CORS allows the frontend origin", h.get("Access-Control-Allow-Origin") == "http://localhost:3000")
s, _, h = call("OPTIONS", "/preferences", origin="http://evil.example")
check("CORS blocks other origins", h.get("Access-Control-Allow-Origin") is None)

# ---- clean up everything this run created
db.execute("delete from user_preferences where user_id in (%s, %s)", (USER, other))
db.execute("delete from custom_options where first_user_id=%s", (USER,))
db.commit()
left = db.execute("select count(*) from user_preferences where user_id in (%s,%s)", (USER, other)).fetchone()[0]
check("test data cleaned up", left == 0)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
