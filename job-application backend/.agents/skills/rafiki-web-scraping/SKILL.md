---
name: rafiki-web-scraping
description: Verify, pilot, and maintain Rafiki's public job-board and employer crawlers. Use for adding careers sources for companies, NGOs, government institutions, and international organizations, or for diagnosing crawl failures, deadlines, and cross-source duplicates.
---

# Rafiki web-scraping skill

Read [the Rafiki web-scraping playbook](../../../agentskills.md) before changing ingestion. Use the backend's `.venv/bin/python`, PostgreSQL source registry, and existing Crawlee adapters.

Verify the publisher and listing URL. Check access, location, complete results, and an explicit future application deadline. Pilot disabled sources individually, inspect the run and database, and enable only sources with a complete live result. Use the existing deduplication and provenance records. Record inaccessible or ambiguous sources for review. Preserve active queues, publisher delays, and the Zoom exclusion.

Use the playbook's provider examples and SQL checks to verify coverage and data quality before reporting results.
