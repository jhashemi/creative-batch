"""Tests T1 to T13 from the build prompt.

Each test records its id and what it checks. Tests that need Larry's real files,
an image engine, a video tool or a model's judgment are skipped with a BLOCKED
reason. They are never reported as passed.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import ROOT, blocked

import cblib
from cblib import (animate_list, contact_sheet, dryrun, feedback, gate_candidates,
                   intake, load, lock, matrix, register, save, stats, validate)

FIX = ROOT / "fixtures"
SAMPLES = ROOT / "tests" / "samples"
BRIEF = load(ROOT / "examples" / "grip-guard.brief.json")
RULES = ROOT / "references" / "product-rules.md"
SKILLS = ["swipe-file-intake", "prompt-deconstruct", "social-best-practices", "product-lock",
          "scenario-matrix", "batch-generate", "selection-gate", "still-to-video"]
COMMANDS = ["brief", "batch", "pick", "animate"]

NO_ENGINE = ("no image engine is connected here. Weavy has no confirmed API or connector, and a live "
             "Grip Guard test needs Larry's real product shots so accuracy can be judged")


def _master():
    return lock(load(SAMPLES / "best-practices.sample.json"), "Grip Guard", FIX / "product", RULES)


def _frontmatter(path):
    text = Path(path).read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, f"{path} has no frontmatter"
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def _picks(run_dir, run_id, keep, reject, video=None):
    data = {"run_id": run_id, "keep": keep, "reject": reject}
    if video is not None:
        data["video"] = video
    save(data, Path(run_dir) / "picks.json")


# ---------- T1 structure ----------

def test_t01_official_validator(label, evidence):
    label("T1", "Plugin passes the official Claude plugin validator")
    if not shutil.which("claude"):
        blocked("the claude CLI is not installed here")
    r = subprocess.run(["claude", "plugin", "validate", str(ROOT)], capture_output=True, text=True, timeout=180)
    out = (r.stdout + r.stderr).strip()
    verdict = next((l.strip(" >") for l in reversed(out.splitlines()) if "Validation" in l), "no verdict line")
    evidence(f"claude plugin validate exit code {r.returncode}: {verdict}")
    assert r.returncode == 0, out


def test_t01_skills_have_frontmatter(label, evidence):
    label("T1", "All 8 skills exist, each SKILL.md names itself and has a description")
    found = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
    assert found == sorted(SKILLS)
    for name in SKILLS:
        fm = _frontmatter(ROOT / "skills" / name / "SKILL.md")
        assert fm.get("name") == name
        assert len(fm.get("description", "")) > 40
    evidence(f"{len(found)} skills: " + ", ".join(SKILLS))


def test_t01_commands_resolve(label, evidence):
    label("T1", "All 4 commands exist and each one names a real skill")
    for cmd in COMMANDS:
        path = ROOT / "commands" / f"{cmd}.md"
        assert path.exists(), cmd
        assert _frontmatter(path).get("description")
        text = path.read_text()
        assert any(s in text for s in SKILLS), f"/{cmd} names no skill"
    fm = _frontmatter(ROOT / "agents" / "accuracy-checker.md")
    assert fm.get("name") == "accuracy-checker"
    evidence("/brief, /batch, /pick, /animate each resolve to a skill; accuracy-checker agent present")


def test_t01_no_em_dashes(label, evidence):
    label("T1", "House rule: no em dashes in any doc, skill, script or config")
    offenders = []
    em_dash = chr(0x2014)  # built from its code point so this file does not trip its own check
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in {".md", ".json", ".py", ".txt"} and ".git" not in p.parts:
            if em_dash in p.read_text(errors="ignore"):
                offenders.append(str(p.relative_to(ROOT)))
    evidence(f"{len(offenders)} files with em dashes")
    assert offenders == []


# ---------- T2 intake ----------

def test_t02_intake_twenty_records(label, evidence, tmp_path):
    label("T2", "Intake returns exactly 20 records, no duplicates, each with tags", "placeholder images")
    out = intake(FIX / "swipe")
    refs = out["references"]
    assert len(refs) == 20
    assert len({r["id"] for r in refs}) == 20
    assert len({r["sha256"] for r in refs}) == 20
    assert all(r["tags"] for r in refs)
    assert validate("references", out) == []
    # an exact duplicate is dropped
    dup = tmp_path / "swipe"
    shutil.copytree(FIX / "swipe", dup)
    shutil.copy(dup / "ref01.png", dup / "ref01-copy.png")
    out2 = intake(dup)
    assert len(out2["references"]) == 20 and len(out2["duplicates"]) == 1
    evidence(f"20 records, 20 unique hashes, tags e.g. {refs[0]['tags']}; a planted duplicate was dropped")


# ---------- T3 deconstruct ----------

def test_t03_components_validator(label, evidence):
    label("T3", "Components validator accepts a complete record and refuses one missing a field", "validator only")
    good = load(SAMPLES / "components.sample.json")
    assert validate("components", good) == []
    bad = json.loads(json.dumps(good))
    del bad[0]["components"]["pose"]
    errs = validate("components", bad)
    assert errs and any("pose" in e for e in errs)
    evidence(f"sample passes; with pose removed: {errs[0]}")


def test_t03_deconstruct_real_swipe(label):
    label("T3", "Deconstruct returns every field for every image of Larry's swipe file")
    blocked("needs Larry's real swipe file. Deconstruction is Claude reading each image, so placeholder tiles would prove nothing")


# ---------- T4 best practices ----------

def test_t04_best_practices_validator(label, evidence):
    label("T4", "Validator enforces at least one keep per category and a reason on every keep and drop", "validator only")
    good = load(SAMPLES / "best-practices.sample.json")
    assert validate("best-practices", good) == []
    no_camera = json.loads(json.dumps(good))
    no_camera["kept"] = [k for k in no_camera["kept"] if k["category"] != "camera"]
    assert any("camera" in e for e in validate("best-practices", no_camera))
    no_reason = json.loads(json.dumps(good))
    no_reason["dropped"][0]["reason"] = ""
    assert validate("best-practices", no_reason)
    evidence("sample passes; an empty category and a blank reason are both refused")


def test_t04_best_practices_real_run(label):
    label("T4", "Best-practices skill keeps and drops components from Larry's swipe file with reasons")
    blocked("needs the deconstructed components from Larry's real swipe file (T3)")


# ---------- T5 product lock ----------

def test_t05_master_has_every_rule_and_reference(label, evidence):
    label("T5", "Every master prompt contains the product reference and every product rule", "placeholder product shots")
    master = _master()
    assert validate("master", master) == []
    for rule in master["product_rules"]:
        assert rule in master["text"]
    for ref in master["product_refs"]:
        assert Path(ref).name in master["text"]
    unconfirmed = [r for r in master["product_rules"] if "TO CONFIRM" in r]
    assert len(master["warnings"]) == len(unconfirmed)
    evidence(f"{len(master['product_rules'])} rules and {len(master['product_refs'])} product images all present; "
             f"{len(master['warnings'])} rules flagged as unconfirmed")


# ---------- T6 matrix ----------

def test_t06_matrix_fifty_unique_prompts(label, evidence):
    label("T6", "10 concepts x 5 versions gives exactly 50 unique prompts with every required field")
    doc = matrix(_master(), BRIEF)
    prompts = doc["prompts"]
    assert len(prompts) == 50
    assert len({p["prompt_id"] for p in prompts}) == 50
    assert len({p["text"] for p in prompts}) == 50
    assert validate("prompts", doc, brief=BRIEF) == []
    by_concept = {}
    for p in prompts:
        by_concept.setdefault(p["concept_id"], set()).add(p["variation"])
    assert all(len(v) == 5 for v in by_concept.values())
    scenarios = {c["id"]: c["scenario"] for c in BRIEF["concepts"]}
    assert all(p["scenario"] == scenarios[p["concept_id"]] for p in prompts)
    evidence("50 prompts, 50 unique ids and texts, 5 distinct variations per concept, scenarios kept word for word")


# ---------- T7 batch ----------

def test_t07_dry_run_manifest(label, evidence, tmp_path):
    label("T7", "Dry run writes a 50-row manifest")
    doc = matrix(_master(), BRIEF)
    run_dir = tmp_path / "runs" / "r1"
    m = dryrun(doc, run_dir, "r1")
    assert len(m["rows"]) == 50
    assert all(r["status"] == "planned" for r in m["rows"])
    assert (run_dir / "manifest.json").exists() and (run_dir / "prompts.json").exists()
    evidence("manifest.json with 50 planned rows, prompts.json copied into the run folder")


def test_t07_register_links_images(label, evidence, tmp_path):
    label("T7", "Saved images are linked to their prompts (1 concept x 5)", "stand-in images, mechanism only")
    doc = matrix(_master(), BRIEF)
    run_dir = tmp_path / "runs" / "r1"
    m = dryrun(doc, run_dir, "r1")
    standins = sorted((FIX / "standin-renders").glob("*.png"))
    rows = [r for r in m["rows"] if r["concept_id"] == "c01"]
    for row, img in zip(rows, standins):
        dest = run_dir / row["image_path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(img, dest)
        register(run_dir, row["prompt_id"], dest, engine="standin")
    m2 = load(run_dir / "manifest.json")
    done = [r for r in m2["rows"] if r["status"] == "generated"]
    assert len(done) == 5
    texts = {p["prompt_id"]: p["text"] for p in doc["prompts"]}
    for r in done:
        assert (run_dir / r["image_path"]).exists()
        assert r["prompt_sha"] == cblib.sha_text(texts[r["prompt_id"]])
    with pytest.raises(ValueError):
        register(run_dir, "c99-v9", dest, engine="standin")
    evidence("5 images registered, each tied to its prompt by id and prompt hash; an unknown prompt id is refused")


def test_t07_live_generation(label):
    label("T7", "A live run of 1 concept x 5 generates 5 real images")
    blocked(NO_ENGINE)


# ---------- T8 accuracy gate ----------

def test_t08_gate_mechanism(label, evidence, tmp_path):
    label("T8", "Gate removes failed images, requires a reason on every result, builds the contact sheet", "mechanism only")
    doc = matrix(_master(), BRIEF)
    run_dir = tmp_path / "runs" / "r1"
    m = dryrun(doc, run_dir, "r1")
    rows = [r for r in m["rows"] if r["concept_id"] == "c01"]
    for row, img in zip(rows, sorted((FIX / "standin-renders").glob("*.png"))):
        dest = run_dir / row["image_path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(img, dest)
        register(run_dir, row["prompt_id"], dest, engine="standin")
    acc = {r["prompt_id"]: {"pass": True, "failed_rules": [], "reason": "matches reference"} for r in rows}
    acc["c01-v2"] = {"pass": False, "failed_rules": [2], "reason": "wrong color"}
    acc["c01-v4"] = {"pass": False, "failed_rules": [4], "reason": "sleeve doubled"}
    save(acc, run_dir / "accuracy.json")
    cands = gate_candidates(run_dir)
    assert [c["prompt_id"] for c in cands] == ["c01-v1", "c01-v3", "c01-v5"]
    sheet = contact_sheet(run_dir, cands)
    assert sheet.exists()
    acc["c01-v3"]["reason"] = ""
    save(acc, run_dir / "accuracy.json")
    with pytest.raises(ValueError):
        gate_candidates(run_dir)
    evidence("2 of 5 failed renders removed, 3 shown on the contact sheet; a result with no reason is refused")


def test_t08_golden_set(label):
    label("T8", "Accuracy checker catches at least 9 of 10 wrong renders and rejects at most 1 of 10 good ones")
    blocked("needs Larry's labeled golden set (10 right, 10 wrong renders) and his confirmed product rules")


# ---------- T9 feedback ----------

def test_t09_feedback_reaches_next_run(label, evidence, tmp_path):
    label("T9", "Run 2's prompts carry run 1's keepers as positive and rejects as negative examples", "stand-in picks")
    master = _master()
    run1 = tmp_path / "runs" / "r1"
    dryrun(matrix(master, BRIEF), run1, "r1")
    _picks(run1, "r1", keep=["c01-v1", "c03-v2"], reject=[{"prompt_id": "c02-v3", "reason": "feels staged"}])
    fb = feedback(run1)
    assert len(fb["positive"]) == 2 and len(fb["negative"]) == 1
    doc2 = matrix(master, BRIEF, feedback=fb)
    assert doc2["feedback_from"] == "r1"
    kept_scenario = next(c["scenario"] for c in BRIEF["concepts"] if c["id"] == "c03")
    for p in doc2["prompts"]:
        kept_line = next(l for l in p["text"].splitlines() if l.startswith("The reviewer kept these"))
        assert kept_scenario in kept_line
        assert "Avoid: feels staged" in p["text"]
    _picks(run1, "r1", keep=["nope-v1"], reject=[])
    with pytest.raises(ValueError):
        feedback(run1)
    evidence("all 50 run-2 prompts include both keepers' directions and the reject reason; a pick for an unknown id is refused")


# ---------- T10 voice ----------

def test_t10_voice_block_on_every_prompt(label, evidence):
    label("T10", "Every scenario prompt carries the brand voice block", "structural check")
    doc = matrix(_master(), BRIEF)
    assert all(p["voice_notes"] and f"Voice and tone: {p['voice_notes']}" in p["text"] for p in doc["prompts"])
    broken = json.loads(json.dumps(doc))
    broken["prompts"][0]["text"] = broken["prompts"][0]["text"].replace("Voice and tone:", "Tone:")
    assert any("voice" in e for e in validate("prompts", broken, brief=BRIEF))
    evidence("voice block present in all 50; a prompt without it is refused")


def test_t10_brand_voice_judgment(label):
    label("T10", "Every scenario prompt passes the brand-voice plugin's check")
    blocked("needs a Grip Guard brand voice guide for the brand-voice plugin to judge against")


# ---------- T11 end to end ----------

def test_t11_stats_and_stop_rule(label, evidence, tmp_path):
    label("T11", "Keep rate is logged per run and the loop stops at 20 keepers or 10 runs", "simulated picks, mechanism only")
    runs = tmp_path / "runs"
    for i, k in enumerate([4, 7, 5, 6], start=1):
        rd = runs / f"r{i}"
        rd.mkdir(parents=True)
        keep = [f"c01-v{j}" for j in range(k)]
        reject = [{"prompt_id": f"c02-v{j}"} for j in range(50 - k)]
        _picks(rd, f"r{i}", keep, reject)
    s = stats(runs)
    assert [r["keep_rate"] for r in s["runs"]] == [0.08, 0.14, 0.1, 0.12]
    assert s["total_keepers"] == 22 and s["done"] and s["runs_needed"] == 4 and s["stop_reason"] == "target"
    runs2 = tmp_path / "runs2"
    for i in range(1, 11):
        rd = runs2 / f"r{i:02d}"
        rd.mkdir(parents=True)
        _picks(rd, f"r{i:02d}", ["c01-v1"], [{"prompt_id": "c01-v2"}])
    s2 = stats(runs2)
    assert s2["done"] and s2["stop_reason"] == "run cap" and s2["total_keepers"] == 10
    evidence("4 simulated runs: keep rates 8%, 14%, 10%, 12%, stopped at 22 keepers; 10 thin runs stop on the run cap")


def test_t11_full_live_run(label):
    label("T11", "Full Grip Guard run with Larry picking until 20 keepers or 10 runs")
    blocked(NO_ENGINE + "; Larry also has to make the picks")


# ---------- T12 video ----------

def test_t12_animate_list(label, evidence, tmp_path):
    label("T12", "Video list takes at most 10 keepers, 9:16, and asks when the choice is unclear", "mechanism only")
    rd = tmp_path / "runs" / "r1"
    keep = [f"c{n:02d}-v1" for n in range(1, 11)] + ["c01-v2", "c02-v2"]
    _picks(rd, "r1", keep, [], video=keep[:10])
    out = animate_list(tmp_path / "runs")
    assert len(out["clips"]) == 10 and not out["needs_selection"]
    assert all(c["format"] == "9:16" for c in out["clips"])
    _picks(rd, "r1", keep, [])
    assert animate_list(tmp_path / "runs")["needs_selection"]
    _picks(rd, "r1", keep, [], video=keep)
    assert animate_list(tmp_path / "runs")["needs_selection"]
    evidence("10 marked keepers become 10 vertical clips; none marked, or 12 marked, asks the person to choose")


def test_t12_render_video(label):
    label("T12", "Ten keepers become ten short-form clips with the product accurate in each")
    blocked("the video tool is not confirmed yet, and Larry has to check each clip")


# ---------- T13 reuse ----------

def test_t13_second_product_no_code_change(label, evidence, tmp_path):
    label("T13", "A second product brief runs from intake to a planned run with no code changes",
          "dry run; reuses the sample art direction because deconstruction needs real images")
    brief_b = load(SAMPLES / "product-b.brief.json")
    refs = intake(FIX / "swipe-b")
    assert validate("references", refs) == []
    master_b = lock(load(SAMPLES / "best-practices.sample.json"), brief_b["product"], FIX / "product-b",
                    SAMPLES / "product-b-rules.md")
    assert validate("master", master_b) == []
    doc = matrix(master_b, brief_b)
    assert validate("prompts", doc, brief=brief_b) == []
    m = dryrun(doc, tmp_path / "runs" / "b1", "b1")
    assert len(m["rows"]) == 4 * 3
    assert any(p["arc_position"].startswith("Peak") for p in doc["prompts"] if p["concept_id"] == "c03")
    evidence("12 references, new product and rules, 4 concepts x 3 versions = 12 planned images, same code")


def test_t13_second_product_live(label):
    label("T13", "The second product brief also runs live")
    blocked(NO_ENGINE)
