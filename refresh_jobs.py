"""Fetch employer job feeds and persist a timestamped snapshot for the dashboard."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from jobhunt import fetch_all, rank_jobs

def main():
    raw, health = fetch_all()
    ranked = rank_jobs(raw, min_score=0)
    snapshot = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "job_count": len(ranked),
        "jobs": ranked,
        "health": health,
    }
    out = ROOT / "data" / "jobs_latest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(ranked)} matched India jobs from {len(health)} feeds to {out}")
    for item in health:
        print(f"{'OK' if item.get('ok') else 'ERROR'} | {item.get('source')} | {item.get('count')} | {item.get('message')}")
    if not health or not any(x.get("ok") for x in health):
        raise SystemExit("No job feed is healthy; snapshot retained for diagnosis.")

if __name__ == "__main__":
    main()
