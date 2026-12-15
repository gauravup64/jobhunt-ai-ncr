# Deploy JOBHUNT AI

The app is a Streamlit dashboard. The repository is private and the job-feed snapshot is committed to `data/jobs_latest.json`.

## Deploy on Streamlit Community Cloud
1. Open https://share.streamlit.io/ and sign in with the GitHub account that owns `gauravup64/jobhunt-ai`.
2. Choose **Create app**.
3. Select repository `gauravup64/jobhunt-ai`, branch `main`, and main file path `app.py`.
4. Choose **Deploy**.
5. If the private repository is not listed, authorize Streamlit Community Cloud for this repository in GitHub's installed-app settings. This is separate from the ChatGPT GitHub connection.

No API keys are currently required for the configured public feeds.

## What to verify after deployment
- Dashboard loads without an exception.
- Preferred locations are selected: Noida, Greater Noida, Delhi NCR, Gurugram, Bhopal, Indore and Jaipur.
- Priority employer leads appear in the first table.
- Employer feed health shows the latest successful snapshot.
- Manual refresh completes and the job table updates.

## Scheduled refresh
GitHub Actions runs **JOBHUNT AI Daily India Job Refresh** every day at 09:00 IST. It also runs when the feed configuration or feed engine changes. The workflow saves the refreshed snapshot to `data/jobs_latest.json`.
