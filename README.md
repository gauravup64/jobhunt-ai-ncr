# JOBHUNT AI v0.4 — India-first job discovery

## Candidate profile
- Target roles: ETL QA Lead, Data QA Lead, QA Lead, Test Lead, QA Manager, Senior QA, Test Analyst, Data Quality and BFSI testing.
- Preferred locations: Noida, Greater Noida, Delhi NCR, Gurugram, Bhopal, Indore and Jaipur.
- Also include India-remote jobs.
- Salary target for ranking context: ₹18–22 LPA (many feeds do not publish salary).

## Public employer feed integrations
- Greenhouse: BrowserStack, Postman, Groww, LeadSquared.
- Lever: Freshworks, CRED, Meesho, Hasura.
- SmartRecruiters: Sutherland.
- Extensible Ashby connector.
Each board is checked independently. A board identifier may be renamed or disabled by its employer; inspect the live health panel before treating it as connected.

## Daily scheduled refresh
GitHub Actions runs the feed refresh at 09:00 Asia/Kolkata every day and commits the latest snapshot to `data/jobs_latest.json`. It can also be started manually from Actions using the **JOBHUNT AI Daily India Job Refresh** workflow. The Streamlit dashboard loads the latest saved snapshot automatically and also supports a manual live refresh.

## Employer feeds currently configured
- Genpact: public Workday CXS search endpoint (QA, ETL, testing and data-quality keywords).
- Sutherland: public SmartRecruiters postings endpoint (paged).
- NucleusTeq: public Breezy HR job-board JSON endpoint.
Other ATS adapters (Greenhouse, Lever, Ashby) are available for verified employer board IDs; they are not populated with guessed IDs. Every configured feed is exercised by the scheduled refresh workflow; feed-health results are stored with the snapshot.

- `candidate_profile.json`: initial 10+ year BFSI / ETL QA profile and skill levels.
- `priority_leads.json`: manually checked high-fit listings, separate from automated feeds.

## Deploy
See [DEPLOYMENT.md](DEPLOYMENT.md) for the Streamlit Community Cloud checklist.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Feed audit
Click **Fetch latest India jobs**. The dashboard reports endpoint health, response count and errors per employer. A healthy HTTP feed does not imply there are jobs in the seven selected cities. Jobs are filtered to India and then to preferred locations.

## Important source limitations
- Naukri, LinkedIn, Indeed, Foundit and Instahyre do not expose a generally available public job-search API for this project. They are not scraped behind logins or access controls.
- Adzuna requires app_id/app_key; Jooble requires API credentials/approval. Add credentials as Streamlit secrets after obtaining them.
- Arbeitnow is disabled by default because its feed is not India-focused.
- Employer boards and job counts change. Feed health is checked at runtime, not assumed from configuration.
- The current build is a feed aggregator and rule-based ranker, not an AI resume matcher yet.
