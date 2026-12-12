# Phase 2 — Profile ("what you have")

Preferences say what a person **wants**. The profile says what they **have**: it is what
Phase 3 uses to check eligibility ("this job needs a Diploma + CPA — you qualify") and what
Phase 4 uses for career advice ("with your Diploma in Accounting, finishing CPA opens 64 more jobs").

## Where we start

The Profile page already exists (`components/profile/profile-workspace.tsx`) with a good
LinkedIn-style layout: Personal Info, headline, bio, links, location, experience, skills,
education, and extras (Languages, Projects, Volunteering, Awards, Publications, Patents).

What is wrong with it today:

| Problem | Why it matters |
|---|---|
| Saved only in the browser (`localStorage`) | The agent and matching can't see it; lost on another device |
| Education is free text ("Qualification or field of study") | Can't tell a Diploma from a Degree, so eligibility checks are impossible |
| Experience has no total years, no function | 37% of jobs ask for years of experience |
| Skills are one comma-separated text box | No suggestions, typos split the same skill |
| Languages are a free-text "extra" | 26% of jobs ask for English, 17% Kiswahili |
| No professional registrations | CPA alone is asked in 4.5% of jobs; nurses, doctors, lawyers can't apply without registration |
| No WhatsApp number | The core product flow sends the Apply button to WhatsApp |
| Birthday and full address are required | Only 0.8% of jobs mention age; asking puts people off |
| Projects live in Job Preferences | They describe what you have, so they belong here |

## What the job data says (1,544 postings)

**Education asked for**: Degree 60% · Diploma 27% · Certificate 16% · Master's 7% · Form IV 3% ·
Form VI 3% · VETA/trade test 2% · PhD 1.5%

**Fields of study asked for most**: Business Administration, Finance, Accounting, Economics,
Mechanical Engineering, Marketing, Education, Banking, Commerce, Computer Science, Nursing,
Logistics, Supply Chain, Agriculture, Electrical Engineering, IT, Hospitality, Public Health,
Mining Engineering, Law, Procurement, HR, Animal Science, Quantity Surveying, Pharmacy…

**Other requirements**: years of experience 37% · English 26% · CV/cover letter 20% ·
computer literacy 19% · Kiswahili 17% · referees 6% · driving licence 5% · CPA 4.5% ·
French 2% · NIDA 2%

## Proposed profile

Same page and layout; sections become structured and saved through the API.

### 1. Personal info (tab)
- First name, last name — required
- **WhatsApp number** — required, `+255` format (new; the agent sends jobs here)
- Email — required
- Region (dropdown, 31 regions) + town — replaces free-text city/country
- Birthday, address, postal code — **optional** (were required)
- Not collected: gender, NIDA number, religion (rarely asked; sensitive)

### 2. Education (multiple entries)
| Field | Type |
|---|---|
| **Level** | Dropdown: Form IV (CSEE) · Form VI (ACSEE) · VETA / NVA Level 1–3 · Basic Technician Certificate (NTA 4) · Technician Certificate (NTA 5) · Ordinary Diploma (NTA 6) · Higher Diploma (NTA 7) · Bachelor's Degree (NTA 8) · Postgraduate Diploma · Master's (NTA 9) · PhD (NTA 10) |
| **Field of study** | Combobox, ~80 fields grouped like the Areas list, type your own (hidden for Form IV/VI) |
| **Institution** | Combobox of Tanzanian universities and colleges (UDSM, SUA, MUHAS, UDOM, IFM, CBE, Mzumbe, ARU, DIT, NIT, TIA, Ardhi, Open University, KCMUCo, St. John's, SAUT, IAA…) plus "Outside Tanzania", type your own |
| **Result** | Depends on level: Division I–IV for Form IV/VI; First class / Upper second / Lower second / Pass (or GPA) for degrees and diplomas |
| **Status** | Completed · Studying now · Expected graduation year |
| Start year, end year | Year pickers |

The highest level is worked out automatically and shown on the profile card.

### 3. Experience (multiple entries)
- Role title — combobox reusing the 191 role titles (type your own)
- Company — combobox reusing the 256 companies (type your own)
- **Job function** — dropdown reusing the 33 Areas
- Employment type — dropdown (Full-time, Contract, Part-time, Internship, Volunteer, Consultancy)
- Start month, end month or **"I work here now"**
- Region, description
- **Total years of experience** is calculated and shown (overlapping jobs counted once)

### 4. Professional registrations (new section)
| Field | Type |
|---|---|
| Body | Dropdown: NBAA (CPA) · ACCA · TNMC (nurses & midwives) · Medical Council (MCT) · Pharmacy Council · Allied Health Professions Council · HLPC (lab) · ERB (engineers) · AQRB (architects & QS) · CRB (contractors) · PSPTB (procurement) · Tanganyika Law Society (advocates) · Veterinary Council · Teachers' Professional Board · Other |
| Status | Registered · In progress / exams · Student member |
| Registration number, expiry | Optional |

### 5. Skills
Combobox with grouped suggestions, type your own, max 30:
computer literacy & MS Office · Excel (advanced) · accounting software (QuickBooks, Sage, Tally, SAP) ·
data (Power BI, SPSS, Stata, KoBo/ODK) · programming · customer service · sales · project management ·
M&E · report writing · procurement (PPRA/NeST) · heavy equipment operation · driving · first aid…

### 6. Languages (replaces the free-text extra)
Language dropdown (Kiswahili, English, French, Arabic, Portuguese, Chinese, German, other) +
level: Basic · Conversational · Fluent · Native.

### 7. Driving licence
Classes held: A (motorcycle) · B (car) · C / C1–C3 (lorry, bus) · D · E (heavy) · none.

### 8. Projects (moved from Job Preferences)
Name, description, website link, GitHub link — the same fields as today.

Volunteering, Awards, Publications and Patents stay as they are.

## How it is built (same pattern as Phase 1)

**Backend**
- Table `user_profiles(user_id, profile jsonb, created_at, updated_at)`
- `GET /api/profile`, `PUT /api/profile` with validation in a new `app/profile.py`
- Profile option lists (education levels, fields of study, institutions, registration bodies,
  skills, languages, licence classes) added to `taxonomy.py` and served by `/api/taxonomy`
- Typed values recorded in `custom_options`, as in Phase 1
- Profiles saved in the browser before this change are offered for upload once, so nobody loses data

**Frontend**
- `lib/profile-storage.ts` switches from `localStorage` to the API
- Education, experience, registrations, skills and languages use the dropdown and tag
  components already built for Job Preferences
- Shimmer skeleton while loading; no savable form if loading fails
- Projects card removed from Job Preferences

**Checks**: a test script like `tests/check_preferences_api.py`, and a full browser round trip.
