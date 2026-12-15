"""JOBHUNT AI v0.4: India-focused public ATS job feeds and matching."""
from __future__ import annotations
import json, re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
TIMEOUT = 20
HEADERS = {"User-Agent": "JOBHUNT-AI/0.4 (public careers feed reader)"}
PREFERRED_LOCATIONS = ["Noida", "Greater Noida", "Delhi NCR", "Gurugram", "Bhopal", "Indore", "Jaipur"]
LOCATION_ALIASES = {
    "noida": ["noida"],
    "greater noida": ["greater noida"],
    "delhi ncr": ["delhi ncr", "new delhi", "delhi", "ncr"],
    "gurugram": ["gurugram", "gurgaon"],
    "bhopal": ["bhopal"],
    "indore": ["indore"],
    "jaipur": ["jaipur"],
}
ROLE_TERMS = [
    "qa lead", "quality assurance lead", "test lead", "test manager",
    "qa manager", "qa engineer", "qa analyst", "quality analyst", "quality assurance", "senior qa", "senior quality", "etl testing",
    "etl tester", "data qa", "data quality", "data test",
    "test analyst", "test engineer", "quality engineer", "software quality", "software tester", "sdet",
    "testing engineer", "automation test", "manual test", "test automation lead", "migration testing", "data validation",
    "functional test", "validation engineer", "bfsI", "banking test",
]
SKILL_TERMS = [
    "sql", "oracle", "etl", "data warehouse", "querysurge", "dbt",
    "python", "api testing", "manual testing", "functional testing",
    "insurance", "bfsi", "playwright", "data migration", "reconciliation",
    "sql developer", "insomnia", "jira", "testrail", "fund accounting",
    "financial services", "wealth management", "capital markets", "test strategy",
]
INDIA_MARKERS = [
    "india", "noida", "greater noida", "gurugram", "gurgaon", "delhi",
    "bhopal", "indore", "jaipur", "mumbai", "pune", "hyderabad",
    "bengaluru", "bangalore", "chennai", "kolkata", "ahmedabad",
    "coimbatore", "remote - india", "india - remote",
]

def load_boards(path: Path | None = None) -> dict[str, Any]:
    with (path or ROOT / "company_boards.json").open(encoding="utf-8") as f:
        return json.load(f)

def _get_json(url: str) -> Any:
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def _status(source: str, started: str, jobs: list[dict], error: str | None = None) -> dict:
    return {"source": source, "ok": error is None, "count": len(jobs),
            "checked_at": started, "message": error or "Public feed reachable"}

def _job(source: str, company: str, title: str, location: str, description: str,
         url: str, date: Any = "", remote: bool = False) -> dict:
    return {"source": source, "company": company, "title": title or "",
            "location": location or "", "description": re.sub(r"<[^>]+>", " ", description or ""),
            "url": url or "", "date": date or "", "remote": remote}

def fetch_greenhouse(token: str, company: str) -> tuple[list[dict], dict]:
    started = datetime.now(timezone.utc).isoformat()
    try:
        data = _get_json(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
        jobs = [_job(f"Greenhouse: {company}", company, x.get("title",""),
                     (x.get("location") or {}).get("name",""), x.get("content",""),
                     x.get("absolute_url",""), x.get("updated_at",""),
                     "remote" in ((x.get("location") or {}).get("name","").lower()))
                for x in data.get("jobs",[])]
        return jobs, _status(f"Greenhouse: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"Greenhouse: {company}", started, [], str(e)[:220])

def fetch_lever(site: str, company: str) -> tuple[list[dict], dict]:
    started = datetime.now(timezone.utc).isoformat()
    try:
        data = _get_json(f"https://api.lever.co/v0/postings/{site}?mode=json")
        jobs = []
        for x in data if isinstance(data,list) else []:
            c = x.get("categories") or {}
            loc = c.get("allLocations") or c.get("location","")
            jobs.append(_job(f"Lever: {company}", company, x.get("text",""), loc,
                x.get("descriptionPlain","") or x.get("description",""),
                x.get("hostedUrl",""), x.get("createdAt",""),
                "remote" in str(loc).lower() or "remote" in str(x.get("workplaceType","")).lower()))
        return jobs, _status(f"Lever: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"Lever: {company}", started, [], str(e)[:220])

def fetch_ashby(slug: str, company: str) -> tuple[list[dict], dict]:
    started = datetime.now(timezone.utc).isoformat()
    try:
        data = _get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        jobs = []
        for x in data.get("jobs",[]):
            loc = x.get("location","")
            jobs.append(_job(f"Ashby: {company}", company, x.get("title",""), loc,
                x.get("descriptionPlain","") or x.get("descriptionHtml",""),
                x.get("jobUrl",""), x.get("publishedAt",""),
                bool(x.get("isRemote")) or "remote" in str(loc).lower()))
        return jobs, _status(f"Ashby: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"Ashby: {company}", started, [], str(e)[:220])

def fetch_smartrecruiters(slug: str, company: str) -> tuple[list[dict], dict]:
    started = datetime.now(timezone.utc).isoformat()
    jobs, offset, total, details_fetched = [], 0, 0, 0
    try:
        while offset < max(total, 1) and offset < 500:
            data = _get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset={offset}")
            total = int(data.get("totalFound", len(data.get("content", []))))
            rows = data.get("content", [])
            for x in rows:
                loc = x.get("location") or {}
                location = ", ".join(str(loc.get(k,"")) for k in ("city","region","country")).strip(", ")
                title = x.get("name","")
                job_id = x.get("id") or str(x.get("ref","")).rstrip("/").split("/")[-1]
                description = ""
                if job_id and details_fetched < 30 and any(t in title.lower() for t in ("qa", "test", "quality", "etl")):
                    try:
                        detail = _get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings/{job_id}")
                        details_fetched += 1
                        sections = (detail.get("jobAd") or {}).get("sections", [])
                        description = " ".join(str(section.get("text","")) for section in sections if isinstance(section,dict))
                    except Exception:
                        pass
                apply_url = f"https://jobs.smartrecruiters.com/{slug}/{job_id}" if job_id else x.get("ref","")
                jobs.append(_job(f"SmartRecruiters: {company}", company, title,
                    location, description, apply_url, x.get("releasedDate",""), "remote" in location.lower()))
            if not rows:
                break
            offset += len(rows)
        return jobs, _status(f"SmartRecruiters: {company}", started, jobs)
    except Exception as e:
        return jobs, _status(f"SmartRecruiters: {company}", started, jobs, str(e)[:220])


def fetch_rss(url: str, company: str) -> tuple[list[dict], dict]:
    """Read public RSS/Atom career feeds without session or login access."""
    started = datetime.now(timezone.utc).isoformat()
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        jobs = []
        for item in root.findall(".//item"):
            title = item.findtext("title", default="")
            link = item.findtext("link", default="")
            description = item.findtext("description", default="")
            posted = item.findtext("pubDate", default="")
            text = BeautifulSoup(description, "html.parser").get_text(" ", strip=True)
            loc = ""
            m = re.search(r"(Noida|Gurugram|Gurgaon|Indore|Bhopal|Jaipur|Delhi NCR)", text, re.I)
            if m:
                loc = m.group(1)
            jobs.append(_job(f"RSS: {company}", company, title, loc, text, link, posted, "remote" in text.lower()))
        return jobs, _status(f"RSS: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"RSS: {company}", started, [], str(e)[:220])

def fetch_breezy(slug: str, company: str) -> tuple[list[dict], dict]:
    """Read an employer's public Breezy HR JSON job board."""
    started = datetime.now(timezone.utc).isoformat()
    try:
        payload = _get_json(f"https://{slug}.breezy.hr/json")
        rows = payload if isinstance(payload, list) else payload.get("positions", payload.get("jobs", []))
        jobs = []
        for item in rows:
            loc = item.get("location") or item.get("locationName") or ""
            if isinstance(loc, dict):
                loc = ", ".join(str(v) for v in loc.values() if v)
            jobs.append(_job(f"Breezy: {company}", company,
                item.get("name") or item.get("title") or "",
                str(loc), item.get("description") or item.get("descriptionText") or "",
                item.get("url") or item.get("applicationUrl") or item.get("shortlink") or "",
                item.get("published_date") or item.get("created_at") or "",
                "remote" in str(loc).lower()))
        return jobs, _status(f"Breezy: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"Breezy: {company}", started, [], str(e)[:220])

def fetch_workday(host: str, tenant: str, site: str, company: str,
                  keywords: list[str]) -> tuple[list[dict], dict]:
    """Query a public Workday CXS search and enrich relevant postings."""
    started = datetime.now(timezone.utc).isoformat()
    base = f"https://{host}/wday/cxs/{tenant}/{site}"
    endpoint = f"{base}/jobs"
    found, seen = [], set()
    try:
        for keyword in keywords:
            response = requests.post(endpoint,
                headers={**HEADERS, "Content-Type":"application/json", "Accept":"application/json"},
                json={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": keyword},
                timeout=TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            for item in payload.get("jobPostings", []):
                path = item.get("externalPath", "")
                url = f"https://{host}{path}" if path.startswith("/") else f"https://{host}/{path}"
                if url in seen:
                    continue
                seen.add(url)
                loc = item.get("locationsText", "") or item.get("location", "")
                description = " ".join(str(x) for x in item.get("bulletFields", []))
                posted = item.get("postedOn", "")
                # Enrich only potentially relevant titles; cap detail requests to keep the feed polite.
                title = item.get("title", "")
                if len(found) < 25 and any(t in title.lower() for t in ("qa", "test", "quality", "etl")):
                    try:
                        detail_response = requests.get(f"{base}{path}", headers={**HEADERS, "Accept":"application/json"}, timeout=TIMEOUT)
                        detail_response.raise_for_status()
                        detail = detail_response.json().get("jobPostingInfo", {})
                        description = BeautifulSoup(detail.get("jobDescription", ""), "html.parser").get_text(" ", strip=True)
                        posted = detail.get("startDate") or posted
                    except Exception:
                        pass
                found.append(_job(f"Workday: {company}", company, title, loc,
                    description, url, posted, "remote" in loc.lower()))
        return found, _status(f"Workday: {company}", started, found)
    except Exception as e:
        return found, _status(f"Workday: {company}", started, found, str(e)[:220])

def fetch_public_career_page(url: str, company: str) -> tuple[list[dict], dict]:
    """Extract visible job blocks from a public employer careers page."""
    started = datetime.now(timezone.utc).isoformat()
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        page_text = soup.get_text(" ", strip=True)
        lines = [x.strip() for x in soup.get_text("\n").splitlines() if x.strip()]
        jobs, seen = [], set()
        # First pass: heading-based extraction for conventional careers pages.
        title_terms = ("qa", "quality", "etl", "test engineer", "test lead", "test manager", "bi test")
        for i, line in enumerate(lines):
            title = re.sub(r"^\d+\.\s*", "", line).strip()
            low = title.lower()
            if len(title) > 100 or not any(term in low for term in title_terms):
                continue
            if low in {"quality engineering", "quality assurance", "careers", "current openings"}:
                continue
            block_lines = lines[i:min(i + 35, len(lines))]
            block = " ".join(block_lines)
            if title in seen or not re.search(r"\b(?:experience|years|yrs)\b", block, re.I):
                continue
            seen.add(title)
            loc = ""
            for candidate in block_lines:
                if re.search(r"(?:job\s+)?location\s*:", candidate, re.I):
                    loc = re.split(r":", candidate, maxsplit=1)[-1].strip()
                    break
            jobs.append(_job(f"Careers page: {company}", company, title, loc, block, url, "", "remote" in loc.lower()))
        # Fallback for pages whose CMS renders role titles outside semantic heading tags.
        known_titles = ["AI Test Engineer", "Senior ETL Test Engineer", "BI Test Engineer",
                        "Associate Software Test Engineer (Automation)", "Senior Test Manager"]
        positions = []
        for title in known_titles:
            idx = page_text.lower().find(title.lower())
            if idx >= 0:
                positions.append((idx, title))
        positions.sort()
        for n, (idx, title) in enumerate(positions):
            if title in seen:
                continue
            end_idx = positions[n + 1][0] if n + 1 < len(positions) else min(len(page_text), idx + 9000)
            block = page_text[idx:end_idx]
            loc_match = re.search(r"Job Location\s*:\s*(.+?)(?=\s+Experience\s*:|\s+No\.\s+of|$)", block, re.I)
            loc = loc_match.group(1).strip() if loc_match else ""
            jobs.append(_job(f"Careers page: {company}", company, title, loc, block, url, "", "remote" in loc.lower()))
            seen.add(title)
        return jobs, _status(f"Careers page: {company}", started, jobs)
    except Exception as e:
        return [], _status(f"Careers page: {company}", started, [], str(e)[:220])

def fetch_all() -> tuple[list[dict], list[dict]]:
    cfg = load_boards()
    jobs, health = [], []
    adapters = [
        ("greenhouse", fetch_greenhouse, "token"),
        ("lever", fetch_lever, "site"),
        ("ashby", fetch_ashby, "slug"),
        ("smartrecruiters", fetch_smartrecruiters, "slug"),
        ("breezy", fetch_breezy, "slug"),
    ]
    for key, fn, id_key in adapters:
        for board in cfg.get(key, []):
            found, status = fn(board[id_key], board["company"])
            jobs.extend(found); health.append(status)

    for feed in cfg.get("rss_feeds", []):
        found, status = fetch_rss(feed["url"], feed["company"])
        jobs.extend(found); health.append(status)
    for board in cfg.get("workday", []):
        found, status = fetch_workday(board["host"], board["tenant"], board["site"], board["company"], board.get("keywords", ["QA", "ETL", "Testing", "Data Quality"]))
        jobs.extend(found); health.append(status)
    for page in cfg.get("career_pages", []):
        found, status = fetch_public_career_page(page["url"], page["company"])
        jobs.extend(found); health.append(status)
    # Keep the legacy feed only as an explicitly global fallback; India filter
    # below prevents German/non-India jobs from contaminating this India-first search.
    if cfg.get("include_arbeitnow", False):
        started = datetime.now(timezone.utc).isoformat()
        try:
            data = _get_json("https://www.arbeitnow.com/api/job-board-api")
            found = [_job("Arbeitnow", x.get("company_name",""), x.get("title",""),
                x.get("location",""), x.get("description",""), x.get("url",""),
                x.get("created_at",""), bool(x.get("remote")))
                for x in data.get("data",[])]
            jobs.extend(found); health.append(_status("Arbeitnow (global; India-filtered)", started, found))
        except Exception as e:
            health.append(_status("Arbeitnow", started, [], str(e)[:220]))
    return jobs, health

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "").lower()).strip()

def is_preferred_location(location: str, remote: bool = False) -> bool:
    loc = _norm(location)
    if remote and any(x in loc for x in ("india", "indian", "anywhere")):
        return True
    if not loc:
        return False
    return any(alias in loc for aliases in LOCATION_ALIASES.values() for alias in aliases)


def matches_selected_location(location: str, selected: str) -> bool:
    loc = _norm(location)
    key = _norm(selected)
    if key not in LOCATION_ALIASES:
        return key in loc
    if key == "noida" and "greater noida" in loc:
        return False
    return any(alias in loc for alias in LOCATION_ALIASES[key])

def is_india_job(job: dict) -> bool:
    loc = _norm(job.get("location",""))
    return any(marker in loc for marker in INDIA_MARKERS) or loc.endswith(", in") or (
        bool(job.get("remote")) and any(x in loc for x in ("india", "indian"))
    )

def score_job(job: dict, target_roles: list[str] | None = None) -> tuple[int, list[str]]:
    title, body, loc = map(_norm, (job.get("title",""), job.get("description",""), job.get("location","")))
    roles = target_roles or ROLE_TERMS
    role_hits = [t for t in roles if _norm(t) in title]
    skill_hits = [t for t in SKILL_TERMS if t in title or t in body]
    preferred = is_preferred_location(loc, bool(job.get("remote")))
    india = is_india_job(job)
    reasons = []
    if role_hits: reasons.append("Role: " + ", ".join(role_hits[:4]))
    if skill_hits: reasons.append("Skills: " + ", ".join(skill_hits[:6]))
    if preferred: reasons.append("Preferred location")
    experience_range = re.search(r"(\d{1,2})\s*[-–]\s*(\d{1,2})\s*(?:years|year|yrs|yr)", body)
    experience_match = re.search(r"(\d{1,2})\s*\+?\s*(?:years|year|yrs|yr)", body)
    experience_requirement = "Not stated"
    experience_bonus = 0
    if experience_range:
        low, high = int(experience_range.group(1)), int(experience_range.group(2))
        experience_requirement = f"{low}–{high} years"
        if low >= 10:
            experience_bonus = 10
        elif high >= 8:
            experience_bonus = 5
        elif high <= 6:
            experience_bonus = -5
    elif experience_match:
        years = int(experience_match.group(1))
        experience_requirement = f"{years}+ years" if "+" in experience_match.group(0) else f"{years} years"
        if years >= 10:
            experience_bonus = 10
        elif years >= 8:
            experience_bonus = 5
        elif years <= 6:
            experience_bonus = -5
    testing_signals = ("testing", "test strategy", "test cases", "test execution", "quality assurance",
                       "quality engineering", "data validation", "etl qa", "data qa", "regression testing",
                       "functional testing", "api testing", "test automation", "defect management")
    role_relevant = bool(role_hits) or any(term in body for term in ("test strategy", "test cases", "test execution", "etl testing", "data testing", "qa team", "qa lead", "regression testing", "functional testing", "api testing", "test automation", "defect management"))
    score = min(100, max(0, len(role_hits)*24 + min(len(skill_hits),6)*7 + (20 if preferred else 0) + experience_bonus))
    if not india or not role_relevant:
        score = 0
    job["experience_requirement"] = experience_requirement
    job["match_score"] = score
    job["match_reasons"] = "; ".join(reasons)
    job["preferred_location_match"] = preferred
    return score, reasons


def posting_age_days(value: Any) -> int | None:
    """Return age in days for ISO dates or common ATS relative-date labels."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip().lower()
    if text in {"today", "posted today"}:
        return 0
    m = re.search(r"(\d+)\s+days?\s+ago", text)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)\s+weeks?\s+ago", text)
    if m:
        return int(m.group(1)) * 7
    if "yesterday" in text:
        return 1
    try:
        dt = datetime.fromisoformat(text.replace("z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).days)
    except ValueError:
        return None

def rank_jobs(jobs: list[dict], min_score: int = 25) -> list[dict]:
    for job in jobs:
        score_job(job)
        job["posted_age_days"] = posting_age_days(job.get("date"))
    unique = {}
    for job in jobs:
        key = job.get("url") or "|".join(str(job.get(k,"")) for k in ("company","title","location"))
        if key not in unique or job["match_score"] > unique[key]["match_score"]:
            unique[key] = job
    return sorted([j for j in unique.values() if j["match_score"] >= min_score],
                  key=lambda j: (j["match_score"], str(j.get("date",""))), reverse=True)
