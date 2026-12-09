import sqlite3
from contextlib import closing

import pytest

from watcher_workflow import run


def check(number, *signals):
    return {
        "check_id": f"check-{number}", "job_id": "job-1", "sequence": number,
        "experience": "6–18 months",
        "observations": [
            {"source": f"source-{index}", "signal": signal, "evidence": signal}
            for index, signal in enumerate(signals)
        ],
    }


@pytest.mark.parametrize(("signal", "outcome", "applied"), [
    ("open", "open", True),
    ("closed", "closed", True),
    ("unavailable", "retry", False),
])
def test_regular_check(tmp_path, signal, outcome, applied):
    result = run(tmp_path / "watcher.db", "check-1", check=check(1, signal))
    assert (result["outcome"], result["applied"]) == (outcome, applied)
    assert (result["minimum"], result["maximum"], result["entry_level"]) == (0.5, 1.5, True)


def test_conflict_resumes_from_disk_and_duplicate_review_has_no_effect(tmp_path):
    database = tmp_path / "watcher.db"
    paused = run(database, "check-1", check=check(1, "open", "closed"))
    assert paused["__interrupt__"][0].value["job_id"] == "job-1"
    completed = run(database, "check-1", decision={"outcome": "open", "evidence": "Verified a new URL"})
    repeated = run(database, "check-1", decision={"outcome": "closed", "evidence": "Duplicate response"})
    assert completed["applied"] is True
    assert repeated["outcome"] == "open"
    assert repeated["review_evidence"] == "Verified a new URL"
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM checks").fetchone() == (1,)


def test_late_review_cannot_overwrite_newer_status(tmp_path):
    database = tmp_path / "watcher.db"
    run(database, "check-1", check=check(1, "open", "closed"))
    run(database, "check-2", check=check(2, "open"))
    completed = run(database, "check-1", decision={"outcome": "closed", "evidence": "Old evidence"})
    assert completed["applied"] is False
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT sequence, outcome FROM current_status").fetchone() == (2, "open")
