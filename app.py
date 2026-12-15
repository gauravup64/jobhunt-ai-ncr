"""JOBHUNT AI India-first job board dashboard."""
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import streamlit as st
from jobhunt import fetch_all, rank_jobs, PREFERRED_LOCATIONS, matches_selected_location

ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "data" / "jobs_latest.json"

def load_snapshot():
    try:
        data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        return data.get("jobs", []), data.get("health", []), data.get("fetched_at")
    except (OSError, ValueError, TypeError):
        return [], [], None


def load_priority_leads():
    try:
        data = json.loads((ROOT / "priority_leads.json").read_text(encoding="utf-8"))
        return data.get("jobs", [])
    except (OSError, ValueError, TypeError):
        return []

st.set_page_config(page_title="JOBHUNT AI", page_icon="🎯", layout="wide")
st.title("🎯 JOBHUNT AI")
st.caption("India-first job discovery · Senior QA / ETL / BFSI · Fresh employer postings")

with st.sidebar:
    st.header("Your job preferences")
    location = st.multiselect("Preferred locations", PREFERRED_LOCATIONS, default=PREFERRED_LOCATIONS)
    include_remote = st.checkbox("Include India-remote roles", value=True)
    min_score = st.slider("Minimum match score", 0, 100, 25, 5)
    freshness = st.selectbox("Posting freshness", ["Past 7 days", "Past 14 days", "Past 30 days", "All dates"], index=2)
    st.caption("Experience: 10+ years")
    st.caption("Salary target: ₹18–22 LPA (when disclosed)")

if "jobs" not in st.session_state:
    cached_jobs, cached_health, cached_at = load_snapshot()
    st.session_state.jobs = cached_jobs
    st.session_state.health = cached_health
    st.session_state.fetched_at = cached_at
if "health" not in st.session_state: st.session_state.health = []
if "fetched_at" not in st.session_state: st.session_state.fetched_at = None

if st.button("🔄 Fetch latest India jobs now", type="primary"):
    with st.spinner("Checking employer career feeds and retrieving postings…"):
        raw, health = fetch_all()
        st.session_state.jobs = rank_jobs(raw, min_score=0)
        st.session_state.health = health
        st.session_state.fetched_at = datetime.now(timezone.utc).isoformat()

jobs = [j for j in st.session_state.jobs if j.get("match_score",0) >= min_score]
if location:
    jobs = [j for j in jobs if any(matches_selected_location(j.get("location",""), selected) for selected in location)
            or (include_remote and j.get("remote") and "india" in j.get("location","").lower())]
else:
    jobs = []
if freshness != "All dates":
    max_age = int(freshness.split()[1])
    jobs = [j for j in jobs if j.get("posted_age_days") is not None and j.get("posted_age_days") <= max_age]

if st.session_state.fetched_at:
    st.caption(f"Latest snapshot: {st.session_state.fetched_at} · Daily scheduled refresh at 09:00 IST; manual refresh available.")
c1,c2,c3 = st.columns(3)
c1.metric("Matching India jobs",len(jobs))
c2.metric("Employer feeds checked",len(st.session_state.health))
c3.metric("Healthy feeds",sum(bool(x.get("ok")) for x in st.session_state.health))


st.subheader("Priority employer leads")
priority = load_priority_leads()
if location:
    priority = [j for j in priority if any(matches_selected_location(j.get("location",""), selected) for selected in location)]
else:
    priority = []
if freshness != "All dates":
    max_age = int(freshness.split()[1])
    priority = [j for j in priority if j.get("posted_age_days") is not None and j.get("posted_age_days") <= max_age]
if priority:
    priority_view = pd.DataFrame([{
        "Fit": j.get("fit"), "Role": j.get("title"), "Company": j.get("company"),
        "Location": j.get("location"), "Experience": j.get("experience"),
        "Posted": j.get("posted") if j.get("posted") != "Not supplied" else f"Not supplied · checked {j.get('verified_at')}",
        "Work mode": j.get("work_mode"), "Salary": j.get("salary"),
        "Source": j.get("source_type"), "Apply": j.get("apply_url")
    } for j in priority])
    st.dataframe(priority_view, use_container_width=True, hide_index=True,
        column_config={"Apply": st.column_config.LinkColumn("Apply", display_text="Open listing")})
    st.caption("Curated leads are manually checked against public listings. Third-party listings are labelled; verify vacancy status and apply on the employer's site.")
else:
    st.info("No curated leads match the selected cities and freshness filter.")

st.subheader("Employer feed connection health")
if st.session_state.health:
    st.dataframe(pd.DataFrame(st.session_state.health),use_container_width=True,hide_index=True)
else:
    st.info("No saved feed snapshot yet. Use **Fetch latest India jobs now** to run the first live connection test.")
st.caption("A healthy feed means its public endpoint responded. Individual vacancies must still be checked for location, experience and availability.")

st.subheader("Matched opportunities")
if jobs:
    view=pd.DataFrame([{"Score":j.get("match_score"),"Role":j.get("title"),"Company":j.get("company"),
        "Location":j.get("location"),"Source":j.get("source"),"Posted":j.get("date") or "Not supplied",
        "Experience fit":j.get("experience_requirement","Not stated"),"Age (days)":j.get("posted_age_days"),"Why matched":j.get("match_reasons"),"Apply":j.get("url")} for j in jobs])
    st.dataframe(view,use_container_width=True,hide_index=True,
        column_config={"Apply":st.column_config.LinkColumn("Apply",display_text="Open job")})
    st.download_button("⬇️ Export matching jobs CSV",view.to_csv(index=False).encode("utf-8"),
        "jobhunt_india_matches.csv","text/csv")
elif st.session_state.health:
    st.warning("No roles match the current filters yet. Review feed errors or lower the match threshold.")
else:
    st.info("Matching jobs will appear here after the first fetch.")
st.divider()
st.caption("Sources: public employer ATS APIs and public careers pages. No login scraping, CAPTCHA bypass or private endpoints.")
