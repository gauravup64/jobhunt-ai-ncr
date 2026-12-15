from jobhunt import rank_jobs, score_job, is_preferred_location, is_india_job, matches_selected_location, posting_age_days

def test_relevant_etl_qa_job_scores_well():
    job = {
        "title": "ETL QA Lead", "company": "Example Bank",
        "location": "Noida, India",
        "description": "SQL, Oracle, ETL testing and data warehouse validation",
        "url": "https://example.com/job/1", "remote": False,
    }
    score, reasons = score_job(job)
    assert score >= 60
    assert reasons
    assert is_india_job(job)

def test_rank_jobs_deduplicates_by_url():
    jobs = [
        {"title":"QA Lead", "company":"A", "location":"Noida, India", "description":"SQL ETL testing", "url":"https://example.com/1"},
        {"title":"QA Lead", "company":"A", "location":"Noida, India", "description":"SQL ETL testing", "url":"https://example.com/1"},
    ]
    ranked = rank_jobs(jobs, min_score=0)
    assert len(ranked) == 1

def test_indore_is_preferred_and_india_job():
    job = {"title":"ETL Tester", "location":"Indore, Madhya Pradesh, India"}
    assert is_india_job(job)
    assert is_preferred_location(job["location"])

def test_non_india_remote_is_not_india_job():
    job = {"title":"QA Engineer", "location":"Remote - Germany", "remote":True}
    assert not is_india_job(job)

def test_ten_plus_year_experience_gets_priority():
    job = {
        "title": "Senior Test Manager",
        "location": "Gurugram, India",
        "description": "Lead QA teams. Requires 10+ years experience in ETL, SQL and BFSI testing.",
        "url": "https://example.com/manager",
    }
    score_job(job)
    assert job["experience_requirement"] == "10+ years"
    assert job["match_score"] > 50

def test_city_filters_do_not_mix_noida_and_greater_noida():
    assert matches_selected_location("Noida, Uttar Pradesh, India", "Noida")
    assert not matches_selected_location("Greater Noida, Uttar Pradesh, India", "Noida")
    assert matches_selected_location("Greater Noida, Uttar Pradesh, India", "Greater Noida")
    assert not matches_selected_location("Gurugram, Haryana, India", "Noida")

def test_data_architect_is_not_ranked_without_testing_responsibilities():
    job = {
        "title": "Data Architect",
        "location": "Gurgaon, India",
        "description": "Build cloud data platforms using SQL, Oracle and ETL pipelines.",
        "url": "https://example.com/data-architect",
    }
    score, _ = score_job(job)
    assert score == 0

def test_india_remote_requires_remote_location_not_description_keyword():
    job = {
        "title": "ETL QA Lead",
        "location": "Hyderabad, India",
        "description": "Testing a remote data pipeline is part of the role.",
        "url": "https://example.com/hyderabad-qa",
        "remote": False,
    }
    score, _ = score_job(job)
    assert "Preferred location" not in job["match_reasons"]

def test_posting_age_parses_relative_dates():
    assert posting_age_days("Posted Today") == 0
    assert posting_age_days("Posted 3 Days Ago") == 3
    assert posting_age_days("2 weeks ago") == 14
    assert posting_age_days("") is None

def test_experience_range_is_not_misreported_as_maximum():
    job = {
        "title": "Delivery Lead QA Lead",
        "location": "Gurugram, India",
        "description": "Requires 8-12 years experience with test strategy and ETL testing.",
        "url": "https://example.com/qa-lead",
    }
    score_job(job)
    assert job["experience_requirement"] == "8–12 years"
