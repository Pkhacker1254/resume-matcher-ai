import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from matcher import data_gen

ROOT = Path(__file__).resolve().parents[1]
FILES = ["candidates.jsonl", "jobs.jsonl", "outcomes.jsonl"]


@pytest.fixture(scope="module")
def data():
    return data_gen.generate(seed=42)


def _parse(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def test_two_separate_runs_are_byte_identical(tmp_path):
    # Fresh processes with different hash seeds catch bugs that calling the
    # function twice in one process would miss (such as set ordering).
    for run, hash_seed in (("a", "1"), ("b", "2")):
        subprocess.run(
            [sys.executable, str(ROOT / "src" / "matcher" / "data_gen.py"),
             "--seed", "42", "--out", str(tmp_path / run)],
            check=True,
            env={**os.environ, "PYTHONHASHSEED": hash_seed},
        )
    for name in FILES:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_committed_files_match_the_generator(tmp_path):
    data_gen.write_dataset(tmp_path, seed=42)
    for name in FILES:
        committed = ROOT / "data" / "synthetic" / name
        assert committed.read_bytes() == (tmp_path / name).read_bytes()


def test_different_seed_gives_different_data(data):
    assert data_gen.generate(seed=7) != data


def test_row_counts(data):
    assert len(data["candidates"]) == 300
    assert len(data["jobs"]) == 60
    assert len(data["outcomes"]) == 1200


def test_columns(data):
    expected = {
        "candidates": {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"},
        "jobs": {"job_id", "title", "required_skills", "preferred_skills", "created_at"},
        "outcomes": {"candidate_id", "job_id", "applied_at", "shortlisted"},
    }
    for table, columns in expected.items():
        assert all(set(row) == columns for row in data[table])


def test_ids_are_unique_and_outcomes_link_to_real_rows(data):
    candidate_ids = {c["candidate_id"] for c in data["candidates"]}
    job_ids = {j["job_id"] for j in data["jobs"]}
    pairs = {(o["candidate_id"], o["job_id"]) for o in data["outcomes"]}
    assert len(candidate_ids) == 300
    assert len(job_ids) == 60
    assert len(pairs) == 1200  # nobody applies to the same job twice
    assert {c for c, _ in pairs} <= candidate_ids
    assert {j for _, j in pairs} <= job_ids


def test_applications_span_six_months_and_follow_the_job_post(data):
    created = {j["job_id"]: _parse(j["created_at"]) for j in data["jobs"]}
    applied = [_parse(o["applied_at"]) for o in data["outcomes"]]
    assert {(t.year, t.month) for t in applied} == {(2026, m) for m in range(1, 7)}
    for outcome, when in zip(data["outcomes"], applied):
        assert when >= created[outcome["job_id"]]


def test_labels_have_both_classes(data):
    labels = [o["shortlisted"] for o in data["outcomes"]]
    assert set(labels) == {0, 1}
    assert 0.2 < sum(labels) / len(labels) < 0.8


def test_messy_skills_are_present(data):
    raw = {s for c in data["candidates"] for s in c["raw_skills"]}
    assert {"Python", "python", "Node.js", "NodeJS"} <= raw  # casing + aliases
    assert any(s != s.strip() for s in raw)  # stray spaces


def test_sparse_fresh_grads_are_present(data):
    fresh = [c for c in data["candidates"] if c["years_exp"] == 0]
    assert len(fresh) >= 30
    assert any(not c["raw_skills"] for c in fresh)
