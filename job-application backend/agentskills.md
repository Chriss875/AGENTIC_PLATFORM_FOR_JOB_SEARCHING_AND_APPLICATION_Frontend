# Rafiki web-scraping skill

Use this skill to verify and add public job boards, employer careers pages, government portals, NGOs, and international organizations to Rafiki. In Codex, invoke `$rafiki-web-scraping`. In another agent, give it this file from the project checkout.

## Start from the registry

Rafiki uses Crawlee to queue and route requests, portal adapters to extract jobs, and PostgreSQL to store canonical vacancies and their source observations. Start in `job-application backend`. Run Python with `.venv/bin/python` and use the backend's local `.env` for PostgreSQL. Keep credentials local.

- `company_sources.json` supplies organization and source records. `source_registry.py` seeds and lists them. One organization can have several independently published feeds or careers pages.
- `company_source_audit.py` and `company_portal_review.py` keep public evidence, validation outcomes, and the reason a route still needs review.
- `official_careers.py` holds employer and provider adapters. `crawl_board.py` routes listing and detail requests. Reuse an existing adapter after comparing real response shapes.
- `scrape_sources.py` handles HTTP policy, deadlines, posting writes, and cross-source reconciliation. `scheduled_scrape.py` selects enabled sources and records runs.
- Leave the frontend, `app/__init__.py`, and `app/db.py` alone for ingestion work unless the user asks. Preserve unrelated edits, active crawls, and their checkpoints.

## Verify, pilot, enable

1. Read the registry, source audit, portal reviews, and last crawl reports. Identify which sources already exist and whether the employer uses multiple channels.
2. Find the employer's official careers or country page. Follow its published links to the employer's recruitment tenant. Record both the page that proves the relationship and the exact listing URL. Use public board copies as secondary evidence and keep their publisher attribution.
3. Check the host's public access policy, HTTP status, and format. Start with HTTP and inspect HTML, JSON-LD, published feeds, or data embedded in the public page. Use Playwright when JavaScript genuinely renders permitted data. Give an external jobs API its own access check.
4. Validate the country scope, actual listing and detail links, page count, and real empty state. Recognize pagination through the listing structure and stable URLs. Reject unrelated “next” links and repeated pages. A blank page, failed API request, or ignored country filter is incomplete coverage.
5. Register the source disabled, run one live pilot, and inspect the saved database data and crawl report. Enable the source only after a complete live check. An explicit empty list may pass. A page monitor can detect changed titles and links, and its status should describe that level of coverage.

```bash
.venv/bin/python source_registry.py list --category company
.venv/bin/python scheduled_scrape.py run --pilot-source SOURCE_KEY
.venv/bin/python scheduled_scrape.py company-scheduled --sources SOURCE_KEY
.venv/bin/python scrape_sources.py --reconcile-only
.venv/bin/python -m unittest discover -s tests -q
```

Use the single-source scheduled command for an enabled source when its daily entry point needs a live check. The macOS company LaunchAgent runs at 03:00 EAT. Board refreshes use their own schedule and archive runs keep separate checkpoints. Preserve the user's Zoom exclusion. Check a stopped archive's exact run ID and stored queue before resuming. Inspect available disk space if a crawler or its logs stop progressing.

## Access outcomes

| Finding | Action |
| --- | --- |
| HTTP 429 or a server response with `Retry-After` | Record the retry time. Site runs on the same hostname share the cooldown and a PostgreSQL lock. Continue with eligible hosts. |
| Transient robots.txt timeout or server failure | Rafiki retries once with a delay. If the policy still cannot load, preserve the error and retry time. Defer listing requests. |
| HTTP 401 or 403, robots denial, challenge, invalid TLS, or off-host redirect | Record the access or validation outcome. Verify a separately published employer page, approved feed, or existing board copy. Preserve TLS and access checks. |
| JavaScript careers page looks empty | Check its underlying job-search response and robots policy before trusting the empty state. Search requests can fail while the page itself loads. |
| PDF or image-based notice | Extract dates from the official document. When the deadline cannot be verified, keep the notice for review. |

Use the configured delays and respect any longer publisher delay. Workday pilots used a 10-second delay. Rafiki keeps its own access policy because Crawlee's generic robots lookup can permit requests after a policy-fetch failure. Avoid proxy rotation, browser disguises, CAPTCHA bypass, and automatically following a restricted route through a second frontend. [Crawlee Quick Start](https://crawlee.dev/python/docs/quick-start) · [Robots.txt support](https://crawlee.dev/python/docs/next/guides/respect-robots-txt-file)

## Deadline and duplicate checks

- Save a vacancy only when it belongs to the requested location and has a confirmed application deadline later than the current time. Use the employer feed, official advert, or corroborated board evidence that identifies the same job. Treat a posting date, board publishing expiry, rolling review, and “open until filled” as insufficient.
- Preserve explicit time zones. When a verified provider field marks the day the listing comes down, the last full day to apply is the preceding day. Workday's `endDate` and Cornerstone's posting expiry were handled this way where verified.
- Prefer exact requisition IDs linked to a known employer tenant. Keep distinct roles, locations, and requisitions separate. Link publisher copies in `posting_source_observations` and maintain one canonical posting. Existing database keys and transactions handle repeat imports.
- Check `current_jobs` for expired or missing deadlines, repeated source URLs, and exact title, employer, and closing-date matches across publishers. Investigate employer aliases and URL variants when they can hide duplicates. Record the outcome for each company, including blocked routes, missing deadlines, and already-saved jobs.

```sql
SELECT count(*) AS current_jobs,
       count(*) FILTER (WHERE deadline_at IS NULL OR deadline_at <= now()) AS invalid_deadlines,
       count(*) - count(DISTINCT source_url) AS duplicate_urls
FROM current_jobs;
```

## Cases to reuse

- **Bayer and Citi.** Their Workday hosts returned HTTP 429. Bayer independently publishes a country-filtered job search on `jobs.bayer.com`. Its public search state identifies the applied country, result count, and each job's location and requisition. Citi independently publishes a server-rendered location search on `jobs.citi.com`. Its result count and explicit Dar es Salaam empty state support a separate daily check. The G4S text search labeled worldwide roles as Tanzania. Its country facet exposed a verified local result count.
- **KCB and Epiroc.** KCB's group careers page links to a public Oracle portal. Ten adverts matched existing jobs. Epiroc's application site links to a SuccessFactors location search, which returned an explicit zero-result state in the Tanzania pilot.
- **NMB and Four Seasons.** NMB board copies differed in employer spelling and used a shared careers landing page. Match its copies by role, date, location and known employer link, and avoid linking ambiguous matches. The official Four Seasons feed established an earlier closing date than the board copy for the same requisition.
- **EACOP and Swissport.** EACOP maintains a separate Tanzania notices page with some image-only adverts. Swissport's official robots lookup timed out twice. Talenthub separately carried Swissport vacancies, but their deadlines had passed.
- **Liquid Intelligent Technologies.** Ajira.co.tz omitted the date for an Enterprise AI Sales Lead advert. Great Tanzania Jobs and FursaHub corroborated the closing date, and the application channel matched the employer's published recruitment contact. Rafiki saved one canonical job.

Keep per-run counts and changing retry times in PostgreSQL or the current audit report. Use this file for the workflow and evidence patterns.
