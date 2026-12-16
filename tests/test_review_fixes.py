"""Regression tests added in the self-review on 2026-12-16.

Each test pins a gap the planted-bug check found, or a bug the edge-case probes found.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ROOT

from cblib import (dryrun, feedback, live_blockers, load, lock, matrix, register, save, stats, validate)

FIX = ROOT / "fixtures"
SAMPLES = ROOT / "tests" / "samples"
BRIEF = load(ROOT / "examples" / "grip-guard.brief.json")
RULES = ROOT / "references" / "product-rules.md"
CB = [sys.executable, "-I", str(ROOT / "scripts" / "cb.py")]


def _master(rules=RULES):
    return lock(load(SAMPLES / "best-practices.sample.json"), "Grip Guard", FIX / "product", rules)


def _cb(*args):
    return subprocess.run(CB + [str(a) for a in args], capture_output=True, text=True, timeout=120)


# ---------- T1: the command line the skills call ----------

def test_t01_command_line_end_to_end(label, evidence, tmp_path):
    label("T1", "Every cb.py subcommand runs from the command line, and errors print a plain message")
    r = tmp_path
    steps = [
        ("validate", "brief", ROOT / "examples" / "grip-guard.brief.json"),
        ("intake", "--swipe", FIX / "swipe", "--out", r / "references.json"),
        ("validate", "references", r / "references.json"),
        ("lock", "--best", SAMPLES / "best-practices.sample.json", "--product", "Grip Guard",
         "--product-dir", FIX / "product", "--out", r / "master.json"),
        ("validate", "master", r / "master.json"),
        ("matrix", "--master", r / "master.json", "--brief", ROOT / "examples" / "grip-guard.brief.json",
         "--out", r / "prompts.json"),
        ("validate", "prompts", r / "prompts.json", "--brief", ROOT / "examples" / "grip-guard.brief.json"),
        ("dryrun", "--prompts", r / "prompts.json", "--run-dir", r / "runs" / "r1"),
    ]
    for step in steps:
        out = _cb(*step)
        assert out.returncode == 0, f"{step[0]}: {out.stdout}{out.stderr}"
    img = r / "runs" / "r1" / "images" / "c01-v1.png"
    img.parent.mkdir(parents=True)
    img.write_bytes((FIX / "standin-renders" / "render-01.png").read_bytes())
    assert _cb("register", "--run-dir", r / "runs" / "r1", "--prompt-id", "c01-v1", "--image", img,
               "--engine", "standin").returncode == 0
    save({"c01-v1": {"pass": True, "reason": "ok"}}, r / "runs" / "r1" / "accuracy.json")
    assert _cb("sheet", "--run-dir", r / "runs" / "r1").returncode == 0
    save({"run_id": "r1", "keep": ["c01-v1"], "reject": [], "video": ["c01-v1"]}, r / "runs" / "r1" / "picks.json")
    for step in [("validate", "picks", r / "runs" / "r1" / "picks.json"),
                 ("feedback", "--run-dir", r / "runs" / "r1"),
                 ("stats", "--runs", r / "runs"),
                 ("animate-list", "--runs", r / "runs", "--out", r / "animate.json")]:
        out = _cb(*step)
        assert out.returncode == 0, f"{step[0]}: {out.stdout}{out.stderr}"
    pre = _cb("preflight", "--run-dir", r / "runs" / "r1")
    assert pre.returncode == 1 and "NOT READY" in pre.stdout
    bad = _cb("register", "--run-dir", r / "runs" / "r1", "--prompt-id", "c99-v9", "--image", img, "--engine", "x")
    assert bad.returncode == 2 and bad.stderr.startswith("error:") and "Traceback" not in bad.stderr
    evidence("all 11 subcommands ran clean; preflight refused the placeholder run; a bad id gave 'error:' and exit 2, no traceback")


# ---------- T3 ----------

def test_t03_one_record_per_reference(label, evidence):
    label("T3", "Components validator refuses two records for the same reference", "validator only")
    good = load(SAMPLES / "components.sample.json")
    twice = good + [json.loads(json.dumps(good[0]))]
    assert any("same reference" in e for e in validate("components", twice))
    evidence("a repeated reference id is refused")


# ---------- T6 ----------

def test_t06_count_and_duplicate_ids_checked(label, evidence):
    label("T6", "Prompt validator refuses a count that doesn't match the brief, and duplicate prompt ids")
    doc = matrix(_master(), BRIEF)
    other = load(SAMPLES / "product-b.brief.json")
    assert any("expected 12 prompts" in e for e in validate("prompts", doc, brief=other))
    dup = json.loads(json.dumps(doc))
    dup["prompts"][1]["prompt_id"] = dup["prompts"][0]["prompt_id"]
    assert "duplicate prompt ids" in validate("prompts", dup)
    evidence("50 prompts checked against a 12-prompt brief is refused; a repeated id is refused")


def test_t06_default_arc_spreads_across_concepts(label, evidence):
    label("T6", "Concepts without an arc are spread across every default arc stage in order")
    doc = matrix(_master(), BRIEF)
    by_concept = {}
    for p in doc["prompts"]:
        by_concept.setdefault(p["concept_id"], p["arc_position"])
    stages = [by_concept[f"c{n:02d}"].split(":")[0] for n in range(1, 11)]
    assert stages[0] == "Arrival" and stages[-1] == "Afterglow"
    assert set(stages) == {"Arrival", "Play", "Peak", "Afterglow"}
    assert stages == sorted(stages, key=["Arrival", "Play", "Peak", "Afterglow"].index)
    evidence("10 concepts: " + ", ".join(stages))


# ---------- T7 ----------

def test_t07_replan_will_not_unlink_images(label, evidence, tmp_path):
    label("T7", "Re-planning a run that already has images is refused unless forced")
    doc = matrix(_master(), BRIEF)
    rd = tmp_path / "runs" / "r1"
    dryrun(doc, rd, "r1")
    img = rd / "images" / "c01-v1.png"
    img.parent.mkdir(parents=True)
    img.write_bytes((FIX / "standin-renders" / "render-01.png").read_bytes())
    register(rd, "c01-v1", img, engine="standin")
    with pytest.raises(ValueError):
        dryrun(doc, rd, "r1")
    assert sum(r["status"] == "generated" for r in load(rd / "manifest.json")["rows"]) == 1
    dryrun(doc, rd, "r1", force=True)
    outside = tmp_path / "elsewhere.png"
    outside.write_bytes(img.read_bytes())
    with pytest.raises(ValueError, match="inside the run folder"):
        register(rd, "c01-v2", outside, engine="standin")
    evidence("re-plan refused with 1 image registered; --force works; an image outside the run folder gets a clear message")


def test_t07_preflight_blocks_placeholder_text(label, evidence, tmp_path):
    label("T7", "A live run is refused while prompts hold placeholder or unconfirmed text")
    blocked = live_blockers(matrix(_master(), BRIEF))
    assert blocked and any("to confirm" in b for b in blocked) and any("placeholder" in b for b in blocked)
    clean_rules = tmp_path / "rules.md"
    clean_rules.write_text("# Rules\n\n## Rules\n\n- The sleeve is visible on the right index finger.\n")
    clean = json.loads(json.dumps(BRIEF))
    clean["voice"]["tone"] = "Real and unexpected, with a little personality."
    for c in clean["concepts"]:
        c["scenario"] = f"Friends on the course, moment {c['id']}."
    assert live_blockers(matrix(_master(clean_rules), clean)) == []
    evidence("current brief: " + "; ".join(blocked) + ". A fully confirmed brief: no blockers")


# ---------- T9 ----------

def test_t09_feedback_stays_short_at_scale(label, evidence, tmp_path):
    label("T9", "After a realistic review (7 kept, 43 rejected) feedback stays short, deduped and non-contradictory")
    doc = matrix(_master(), BRIEF)
    rd = tmp_path / "runs" / "r1"
    dryrun(doc, rd, "r1")
    ids = [p["prompt_id"] for p in doc["prompts"]]
    rejects = [{"prompt_id": i, "reason": "feels staged" if n < 3 else ""} for n, i in enumerate(ids[7:])]
    save({"run_id": "r1", "keep": ids[:7], "reject": rejects}, rd / "picks.json")
    doc2 = matrix(_master(), BRIEF, feedback=feedback(rd))
    base = len(doc["prompts"][0]["text"].splitlines())
    for p in doc2["prompts"]:
        lines = p["text"].splitlines()
        extra = lines[base:]
        assert len(extra) <= 1 + 5
        assert len(extra) == len(set(extra))
        kept_line = next(l for l in extra if l.startswith("The reviewer kept these"))
        assert len(kept_line.split(": ", 1)[1].split("; ")) <= 5
        assert not any("no reason" in l for l in extra)
        assert not any(l.startswith("Avoid") and p["variation"].rstrip(".") in l for l in extra)
    evidence(f"each prompt grew by {len(doc2['prompts'][0]['text'].splitlines()) - base} lines (was 50 before the fix)")


def test_t09_kept_and_rejected_pick_refused(label, evidence):
    label("T9", "A pick that is both kept and rejected is refused")
    bad = {"run_id": "r1", "keep": ["c01-v1"], "reject": [{"prompt_id": "c01-v1"}]}
    assert validate("picks", bad)
    evidence("refused: " + validate("picks", bad)[0])


# ---------- T11 ----------

def test_t11_exact_target_and_run_order(label, evidence, tmp_path):
    label("T11", "The loop stops at exactly 20 keepers, and runs r1 to r10 are read in order", "simulated picks")
    runs = tmp_path / "runs"
    for i in range(1, 6):
        (runs / f"r{i}").mkdir(parents=True)
        save({"run_id": f"r{i}", "keep": [f"c01-v{j}" for j in range(4)], "reject": []}, runs / f"r{i}" / "picks.json")
    s = stats(runs)
    assert s["total_keepers"] == 20 and s["runs_needed"] == 5 and s["stop_reason"] == "target"
    runs2 = tmp_path / "runs2"
    for i in range(1, 11):
        (runs2 / f"r{i}").mkdir(parents=True)
        k = 3 if i <= 7 else 0
        save({"run_id": f"r{i}", "keep": [f"c01-v{j}" for j in range(k)], "reject": [{"prompt_id": "c02-v1"}]},
             runs2 / f"r{i}" / "picks.json")
    s2 = stats(runs2)
    assert [r["run_id"] for r in s2["runs"]] == [f"r{i}" for i in range(1, 11)]
    assert s2["runs_needed"] == 7
    evidence("20 keepers after 5 runs stops on target; r1..r10 read in order, stop at r7 (was r8 before the fix)")
