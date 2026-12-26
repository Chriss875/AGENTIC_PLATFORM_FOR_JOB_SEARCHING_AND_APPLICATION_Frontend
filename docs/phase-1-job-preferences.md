# Phase 1 — Job Preferences: what the dropdowns should be

Grounded in the 1,350 active postings in `source_postings` (Dec 2026), scraped from 10 Tanzanian boards.
Percentages below are rough keyword counts over title + posting text, good enough to rank priorities.

## Principle: Preferences vs Profile

| Preferences = **what you want** (this phase) | Profile = **what you have** (Phase 2) |
|---|---|
| Job function, role titles, career level | Education level, field of study, NTA level |
| Employment type, employer type, industries | Professional registration (CPA, TNMC, MCT, ERB…) |
| Regions, relocation, work mode | Years of experience, skills, languages |
| Salary floor | Driving licence class |
| How the agent behaves (apply mode, WhatsApp) | CV, certificates, projects |

Preferences drive **filtering and ranking**. Profile drives **eligibility and career intelligence**.
→ The current **Projects** card belongs in Profile, not Preferences.

## What the data says (why the current form must change)

- Current options are tech-only (Engineering / Data / Design, "Data Engineer"…). Real market: Health 31%, ICT 31%*, Banking/Finance 27%, Manufacturing 26%, Education 19%, Sales 18%, Mining/Energy 17%, Logistics 16%, Government 17%, Hospitality 13%. (*ICT is inflated by the word "IT"/"data" appearing in other ads.)
- Remote is only **3.3%**, hybrid **0.7%** → work mode is a minor field; **region + willingness to relocate** matter far more.
- Locations: Dar 61%, Arusha 11%, then Geita, Morogoro, Mtwara, Zanzibar, Kahama, Moshi, Mwanza, Shinyanga… Postings use towns (Kahama, Tarime, Bukoba) — the backend must map **town → region**.
- Experience asked: 1–2 yrs 14%, 3–5 yrs 35%, 6+ yrs 16%, fresh/no experience only ~3% → show **years** next to each level.
- Employment: full-time/permanent 22%, contract/fixed-term 20%, consultancy 5%, internship 3%, volunteer 2%.
- Salary disclosed in only **~6%** of ads → salary is a **ranking signal, never a hard filter**.
- Big employers are recruitment agencies (Humanvalue, HSD) and "Employer not disclosed" → users need an **agency/undisclosed** toggle.
- Employer names are duplicated ("NBC" ×2, "Vodacom"/"Vodacom Tanzania", "EAC" ×2) → company suggestions need normalization first.

## The dropdowns

All options are stored as **stable IDs** (e.g. `health_medical`), not display text, so Phase 3 can classify every job into the same taxonomy. Typed custom values stay allowed for role titles and companies only.

### 1. Role — "What do you want to do?"

**Job function** — multi-select combobox, max 3
| ID | Label |
|---|---|
| accounting_finance | Accounting & Finance |
| banking_insurance | Banking, Microfinance & Insurance |
| sales_bizdev | Sales & Business Development |
| marketing_comms | Marketing & Communications |
| customer_service | Customer Service & Call Centre |
| admin_office | Administration & Office Support |
| human_resources | Human Resources |
| procurement_logistics | Procurement, Supply Chain & Logistics |
| health_medical | Healthcare & Medical |
| pharmacy_lab | Pharmacy & Laboratory |
| education_teaching | Education & Teaching |
| ict_software | ICT & Software |
| data_analytics | Data, Statistics & M&E |
| engineering | Engineering (Civil, Electrical, Mechanical) |
| construction_trades | Construction & Skilled Trades |
| mining_energy | Mining, Oil, Gas & Energy |
| manufacturing | Manufacturing & Production |
| agriculture | Agriculture, Livestock & Fisheries |
| hospitality_tourism | Hospitality, Tourism & Food |
| legal_compliance | Legal & Compliance |
| ngo_programmes | NGO Programmes & Development |
| research_consulting | Research & Consulting |
| creative_media | Media, Design & Creative |
| security | Security & Safety (HSE) |
| driving_transport | Driving & Transport |
| management | Management & Executive |

**Role titles** — typeable combobox; suggestions are **filtered by the chosen functions** (examples from real postings):
- Accounting & Finance: Accountant, Accounts Assistant, Finance Officer, Finance Manager, Internal Auditor, Tax Officer
- Banking: Relationship Manager, Credit/Loan Officer, Bank Teller, Insurance Sales Agent, Risk Officer
- Sales: Sales Representative, Sales Executive, Route Sales Supervisor, Territory Manager, Medical Representative
- Health: Registered Nurse, Enrolled Nurse, Clinical Officer, Medical Doctor, Radiographer, Specialist (Paediatrician, Cardiologist)
- Pharmacy & Lab: Pharmaceutical Technician, Pharmacist, Laboratory Technologist, Lab Chemist
- Education: Teacher (Science/Maths/Languages/ICT), Primary Teacher, Tutor, Assistant Lecturer
- ICT: IT Support Officer, Software Developer, Network Administrator, ICT Officer, Systems Administrator
- Engineering: Civil Engineer, Electrical Engineer, Mechanical Engineer, Site Engineer, Auto Electrician, Biomedical Technician
- Mining & Energy: Mining Engineer, Geologist, Driller, Plant Operator, Electrical Supervisor
- Hospitality: Chef/Cook, Waiter/Waitress, Housekeeping, Receptionist, Camp Manager, Barman
- Logistics: Storekeeper, Procurement Officer, Clearing & Forwarding Officer, Driver, Warehouse Supervisor
- (…one list per function; maintained in the shared taxonomy file)

**Career level** — checkboxes, each shows years:
| ID | Label | Years |
|---|---|---|
| internship | Internship / Field attachment | student |
| graduate | Graduate trainee / Fresh graduate | 0–1 |
| entry | Entry level | 1–2 |
| mid | Mid level | 3–5 |
| senior | Senior | 6–10 |
| manager | Manager / Head of department | 8+ |
| executive | Director / Executive | 10+ |

**Employment type** — checkboxes: Full-time (permanent) · Fixed-term contract · Part-time · Internship · Graduate trainee programme · Consultancy · Volunteer · Temporary / Casual

### 2. Employer — "Who do you want to work for?"

**Employer type** — checkboxes (very Tanzanian, strong differentiator):
Private company (local) · Multinational · Government – Public Service (Ajira portal) · Parastatal / Public institution · NGO / INGO · UN & regional bodies (EAC, WHO, UNFPA) · Faith-based / Mission (hospitals, schools) · University / Academic · Startup

**Industries** — multi-select combobox: Banking & Finance · Insurance · Telecommunications · Healthcare · Education · Mining · Oil, Gas & Energy · Manufacturing & FMCG · Agriculture & Agribusiness · Construction & Real Estate · Hospitality & Tourism · Logistics & Transport · Retail & Wholesale · ICT & Technology · Government & Public Sector · Development / NGO · Media & Advertising · Legal & Professional Services · Automotive · Security services

**Target companies** — typeable; suggestions = normalized top employers from the DB (live, not hard-coded).

**Companies to avoid** — typeable (new). The agent never applies to these.

**Recruitment agency / undisclosed employer postings** — radio: Include · Include but tell me · Exclude

### 3. Location — "Where can you work?"

**Preferred regions** — multi-select; first option **Anywhere in Tanzania**, then all 31 regions:
Dar es Salaam, Arusha, Dodoma, Mwanza, Mbeya, Morogoro, Kilimanjaro, Tanga, Pwani, Geita, Shinyanga, Mara, Kagera, Kigoma, Tabora, Singida, Iringa, Njombe, Ruvuma, Mtwara, Lindi, Rukwa, Katavi, Songwe, Simiyu, Manyara;
Zanzibar: Mjini Magharibi, Unguja North, Unguja South, Pemba North, Pemba South.
Plus **East Africa (Kenya, Uganda, Rwanda)** and **International**.

**Willing to relocate** — select: No · Within my region · Anywhere in Tanzania · East Africa · Anywhere

**Work mode** — checkboxes: On-site · Hybrid · Remote (keep, but small — 4% of jobs)

**Open to field / camp-based work** (mines, plantations, field projects, rotation schedules) — yes / no

### 4. Pay — "What do you expect?"

**Minimum monthly salary (gross)** — select:
Any · TZS 300k+ · 500k+ · 1M+ · 2M+ · 3.5M+ · 5M+ · 8M+  (toggle TZS / USD for NGO/UN roles)

**Include jobs that don't show salary** — on by default (94% don't).

### 5. Your agent — "How should we work for you?" (the experience we sell)

| Setting | Options | Default |
|---|---|---|
| Apply mode | Only notify me · Ask me on WhatsApp, then apply · Apply automatically to strong matches, tell me after | Ask me on WhatsApp |
| Minimum match to notify | 60% · 70% · 80% · 90% | 70% |
| Applications per week (cap) | 5 · 10 · 20 · No limit | 10 |
| WhatsApp alerts | Instantly · Morning digest (07:00) · Evening digest (18:00) | Instantly |
| Message language | Kiswahili · English | Kiswahili |
| Quiet hours | e.g. 21:00 – 07:00 | 21:00 – 07:00 |
| Closing-soon alerts | Tell me about good matches closing within 48h | On |
| Dealbreakers | Commission-only pay · Requires own vehicle · Night shifts · Requires relocation · Requires travel >50% | none |

Always on, not a setting: **scam guard** — never apply to postings that ask for money to apply/interview.

## Data model (backend)

- `taxonomy` lives in one shared file (backend) served at `GET /api/taxonomy` so the frontend dropdowns and the job classifier use **the same IDs**.
- `user_preferences` table: `user_id`, `preferences jsonb`, `version`, `updated_at`.
- `job_attributes` (Phase 3 prep): per posting → `function_ids[]`, `industry_id`, `region_id`, `career_level`, `employment_type`, `employer_type`, `salary_min/max`, `education_required`, `years_required`, extracted by an LLM from `posting_text` (the scraped `facts_text` is currently almost empty).

## Phases

1. **Job preferences** (this doc): new taxonomy + form + backend storage.
2. **Profile**: education (Form IV → PhD, NTA levels), field of study, registrations, experience, skills, languages, CV; move Projects here.
3. **Job enrichment + semantic matching**: classify jobs into the taxonomy, embed jobs and profiles, hard filters from preferences/profile, rank by embedding similarity + rules, explain the match score.
4. **Career intelligence**: "with your Diploma in Clinical Medicine you qualify for X; add skill Y to reach Z", built from the skill/education requirements across the job corpus.
5. **Agent loop**: WhatsApp notify → Apply → submit (email/portal) → issues to the app → monitor replies.
