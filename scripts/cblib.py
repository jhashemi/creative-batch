"""creative-batch pipeline helpers.

Only the deterministic parts live here: reading files, checking shapes, assembling
prompts, planning runs and keeping score. Judgment steps (deconstructing images,
choosing best practices, checking product accuracy, picking keepers) live in the
skills and the agent, and the picks always belong to a person.
"""
import datetime
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
REFERENCES = ROOT / "references"
CATEGORIES = ["composition", "pose", "lighting", "styling", "setting", "camera"]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
TARGET_KEEPERS = 20
RUN_CAP = 10
MAX_CLIPS = 10
FEEDBACK_MAX = 5
LIVE_BLOCKERS = ["to confirm", "placeholder"]

COLORS = {
    "black": (20, 20, 20), "white": (240, 240, 240), "gray": (128, 128, 128),
    "red": (200, 40, 40), "orange": (240, 140, 40), "yellow": (230, 200, 60),
    "green": (50, 140, 60), "blue": (40, 90, 190), "purple": (120, 70, 150),
    "pink": (230, 130, 170), "brown": (130, 85, 50),
}
RATIOS = {"1:1": 1.0, "4:5": 0.8, "2:3": 2 / 3, "9:16": 9 / 16, "3:2": 1.5, "16:9": 16 / 9, "4:3": 4 / 3, "3:4": 0.75}


# ---------- files ----------

def load(path):
    return json.loads(Path(path).read_text())


def save(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")
    return path


def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def list_section(path, heading):
    """Return the '- ' bullet lines under a '## heading' in a markdown file."""
    items, inside = [], False
    for line in Path(path).read_text().splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().lower() == heading.lower()
            continue
        if inside and line.startswith("- "):
            items.append(line[2:].strip())
    if not items:
        raise ValueError(f"no '- ' items under '## {heading}' in {path}")
    return items


def _images(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_EXT)


# ---------- intake ----------

def _auto_tags(img):
    from PIL import Image
    w, h = img.size
    orient = "square" if abs(w - h) / max(w, h) < 0.05 else ("portrait" if h > w else "landscape")
    ratio = min(RATIOS, key=lambda k: abs(RATIOS[k] - w / h))
    avg = img.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    color = min(COLORS, key=lambda k: math.dist(COLORS[k], avg))
    return [orient, f"aspect {ratio}", f"color {color}"]


def intake(swipe_dir):
    from PIL import Image
    refs, seen, dups = [], {}, []
    for path in _images(swipe_dir):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            dups.append(str(path))
            continue
        seen[digest] = path
        with Image.open(path) as img:
            w, h = img.size
            tags = _auto_tags(img)
        refs.append({"id": f"ref{len(refs) + 1:02d}", "path": str(path), "sha256": digest,
                     "width": w, "height": h, "tags": tags})
    return {"swipe_dir": str(swipe_dir), "references": refs, "duplicates": dups}


# ---------- validation ----------

def _schema_errors(kind, data):
    import jsonschema
    schema = load(SCHEMAS / f"{kind}.schema.json")
    validator = jsonschema.Draft202012Validator(schema)
    return [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}"
            for e in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))]


def validate(kind, data, brief=None):
    """Return a list of problems; an empty list means valid."""
    errors = _schema_errors(kind, data)
    if errors:
        return errors
    if kind == "references":
        refs = data["references"]
        if len({r["id"] for r in refs}) != len(refs):
            errors.append("duplicate reference ids")
        if len({r["sha256"] for r in refs}) != len(refs):
            errors.append("duplicate images (same hash)")
    elif kind == "components":
        ids = [c["reference_id"] for c in data]
        if len(set(ids)) != len(ids):
            errors.append("more than one record for the same reference")
    elif kind == "best-practices":
        kept = {k["category"] for k in data["kept"]}
        for cat in CATEGORIES:
            if cat not in kept:
                errors.append(f"no kept value for category '{cat}'")
        for side in ("kept", "dropped"):
            for i, e in enumerate(data[side]):
                if not e["reason"].strip():
                    errors.append(f"{side}/{i}: blank reason")
    elif kind == "master":
        for rule in data["product_rules"]:
            if rule not in data["text"]:
                errors.append(f"product rule missing from master text: {rule}")
        for ref in data["product_refs"]:
            if Path(ref).name not in data["text"]:
                errors.append(f"product reference missing from master text: {Path(ref).name}")
    elif kind == "prompts":
        prompts = data["prompts"]
        if len({p["prompt_id"] for p in prompts}) != len(prompts):
            errors.append("duplicate prompt ids")
        if len({p["text"] for p in prompts}) != len(prompts):
            errors.append("two or more prompts have identical text")
        for p in prompts:
            if f"Voice and tone: {p['voice_notes']}" not in p["text"]:
                errors.append(f"{p['prompt_id']}: voice block missing from text")
        if brief is not None:
            expected = len(brief["concepts"]) * brief.get("versions_per_concept", 5)
            if len(prompts) != expected:
                errors.append(f"expected {expected} prompts, found {len(prompts)}")
    elif kind == "picks":
        ids = data["keep"] + [r["prompt_id"] for r in data["reject"]]
        if len(set(ids)) != len(ids):
            errors.append("a prompt is both kept and rejected, or listed twice")
    return errors


# ---------- product lock ----------

def lock(best, product, product_dir, rules_path):
    problems = validate("best-practices", best)
    if problems:
        raise ValueError("best-practices.json is not valid: " + "; ".join(problems))
    rules = list_section(rules_path, "Rules")
    refs = [str(p) for p in _images(product_dir)]
    if not refs:
        raise ValueError(f"no product images in {product_dir}")
    grouped = {cat: [k["value"] for k in best["kept"] if k["category"] == cat] for cat in CATEGORIES}
    lines = [f"Product: {product}. Match the product reference images exactly: "
             + ", ".join(Path(r).name for r in refs) + ".",
             "Product rules, all must hold:"]
    lines += [f"{i}. {rule}" for i, rule in enumerate(rules, start=1)]
    lines.append("Art direction:")
    for cat, vals in grouped.items():
        # poses come from other people's photos; the scene decides which one fits
        name = "Pose ideas, use only where they fit the scene" if cat == "pose" else cat.capitalize()
        lines.append(f"- {name}: " + " / ".join(vals))
    warnings = [f"unconfirmed product rule: {r}" for r in rules if "TO CONFIRM" in r]
    return {"product": product, "product_refs": refs, "product_rules": rules,
            "components": grouped, "text": "\n".join(lines), "warnings": warnings}


# ---------- scenario matrix ----------

def _voice(brief):
    v = brief["voice"]
    return " ".join([v["tone"]] + list(v.get("notes", [])))


def _dedupe(items):
    seen, out = set(), []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def feedback_lines(feedback, cap=FEEDBACK_MAX):
    """Turn a run's picks into a few short prompt lines.

    Kept shots are offered as a feel to match, never as a pose to copy, so they do not
    fight the prompt's own Variation line. Rejects only become lines when the reviewer
    gave a reason: a bare reject carries no instruction. Duplicates are merged and each
    list is capped, so a big review cannot bury the prompt.
    """
    kept = _dedupe(f"{k['scenario']} ({k['variation'].rstrip('.')})" for k in feedback["positive"])[:cap]
    reasons = _dedupe(n.get("reason", "") for n in feedback["negative"])[:cap]
    lines = []
    if kept:
        lines.append("The reviewer kept these last run. Match their feel, not their exact pose: " + "; ".join(kept) + ".")
    lines += [f"Avoid: {r}" for r in reasons]
    return lines


def matrix(master, brief, feedback=None, variations_path=None, arc_path=None):
    variations = list_section(variations_path or REFERENCES / "variations.md", "Variations")
    arc = list_section(arc_path or REFERENCES / "arc.md", "Default arc")
    n = brief.get("versions_per_concept", 5)
    if n > len(variations):
        raise ValueError(f"versions_per_concept is {n} but only {len(variations)} variations are defined")
    concepts = brief["concepts"]
    voice = _voice(brief)
    fb_lines = feedback_lines(feedback) if feedback else []
    prompts = []
    for i, c in enumerate(concepts):
        arc_pos = c.get("arc") or arc[math.floor(i * len(arc) / len(concepts))]
        for v in range(1, n + 1):
            variation = variations[v - 1]
            parts = [master["text"],
                     f"Scene: {c['scenario']}",
                     f"Variation: {variation}",
                     f"Emotional arc: {arc_pos}",
                     f"Voice and tone: {voice}",
                     "Formats: " + ", ".join(brief["formats"])]
            parts += fb_lines
            prompts.append({"prompt_id": f"{c['id']}-v{v}", "concept_id": c["id"], "version": v,
                            "scenario": c["scenario"], "variation": variation, "arc_position": arc_pos,
                            "voice_notes": voice, "formats": list(brief["formats"]),
                            "text": "\n".join(parts)})
    return {"brief": brief["name"], "product": master["product"],
            "feedback_from": feedback["run_id"] if feedback else None, "prompts": prompts}


# ---------- runs ----------

def live_blockers(prompts_doc):
    """Placeholder or unconfirmed text that must not reach an image engine."""
    found = {}
    for p in prompts_doc["prompts"]:
        low = p["text"].lower()
        for needle in LIVE_BLOCKERS:
            if needle in low:
                found.setdefault(needle, []).append(p["prompt_id"])
    return [f"{len(ids)} prompts still contain '{needle}' text, e.g. {ids[0]}" for needle, ids in found.items()]


def run_key(path):
    """Sort run folders in the order they were made: r2 before r10, dates in date order."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", Path(path).name)]


def _run_dirs(runs_dir):
    return sorted((p for p in Path(runs_dir).iterdir() if (p / "picks.json").exists()), key=run_key)


def dryrun(prompts_doc, run_dir, run_id, force=False):
    run_dir = Path(run_dir)
    old = run_dir / "manifest.json"
    if old.exists() and not force:
        done = sum(r["status"] == "generated" for r in load(old)["rows"])
        if done:
            raise ValueError(f"{run_dir} already has {done} generated images; re-planning would unlink them. "
                             "Use a new run id, or force it.")
    save(prompts_doc, run_dir / "prompts.json")
    rows = [{"prompt_id": p["prompt_id"], "concept_id": p["concept_id"], "version": p["version"],
             "prompt_sha": sha_text(p["text"]), "image_path": f"images/{p['prompt_id']}.png",
             "status": "planned", "engine": None, "generated_at": None}
            for p in prompts_doc["prompts"]]
    blockers = live_blockers(prompts_doc)
    manifest = {"run_id": run_id, "created": _now(), "brief": prompts_doc["brief"],
                "feedback_from": prompts_doc.get("feedback_from"),
                "live_ready": not blockers, "live_blockers": blockers, "rows": rows}
    save(manifest, run_dir / "manifest.json")
    return manifest


def register(run_dir, prompt_id, image_path, engine):
    run_dir = Path(run_dir)
    manifest = load(run_dir / "manifest.json")
    row = next((r for r in manifest["rows"] if r["prompt_id"] == prompt_id), None)
    if row is None:
        raise ValueError(f"prompt id {prompt_id} is not in this run")
    if not Path(image_path).exists():
        raise ValueError(f"image not found: {image_path}")
    resolved = Path(image_path).resolve()
    if run_dir.resolve() not in resolved.parents:
        raise ValueError(f"save the image inside the run folder first (planned path: {row['image_path']})")
    row.update(status="generated", engine=engine, generated_at=_now(),
               image_path=str(resolved.relative_to(run_dir.resolve())))
    save(manifest, run_dir / "manifest.json")
    return row


# ---------- selection gate ----------

def gate_candidates(run_dir):
    run_dir = Path(run_dir)
    manifest = load(run_dir / "manifest.json")
    acc_path = run_dir / "accuracy.json"
    if not acc_path.exists():
        raise ValueError("no accuracy.json: run the accuracy-checker agent first")
    acc = load(acc_path)
    out = []
    for row in manifest["rows"]:
        if row["status"] != "generated":
            continue
        result = acc.get(row["prompt_id"])
        if result is None:
            raise ValueError(f"{row['prompt_id']}: no accuracy result")
        if not str(result.get("reason", "")).strip():
            raise ValueError(f"{row['prompt_id']}: accuracy result has no reason")
        if result["pass"]:
            out.append(row)
    return out


def contact_sheet(run_dir, candidates, out_name="contact-sheet.png", thumb=240, cols=5):
    from PIL import Image, ImageDraw
    run_dir = Path(run_dir)
    if not candidates:
        raise ValueError("nothing passed the accuracy check")
    rows = math.ceil(len(candidates) / cols)
    label_h = 22
    sheet = Image.new("RGB", (cols * thumb, rows * (thumb + label_h)), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    for i, row in enumerate(candidates):
        with Image.open(run_dir / row["image_path"]) as img:
            img = img.convert("RGB")
            img.thumbnail((thumb, thumb))
            x, y = (i % cols) * thumb, (i // cols) * (thumb + label_h)
            sheet.paste(img, (x + (thumb - img.width) // 2, y + (thumb - img.height) // 2))
            draw.text((x + 6, y + thumb + 4), row["prompt_id"], fill=(0, 0, 0))
    path = run_dir / out_name
    sheet.save(path)
    return path


def feedback(run_dir):
    run_dir = Path(run_dir)
    picks = load(run_dir / "picks.json")
    problems = validate("picks", picks)
    if problems:
        raise ValueError("picks.json is not valid: " + "; ".join(problems))
    prompts = {p["prompt_id"]: p for p in load(run_dir / "prompts.json")["prompts"]}
    unknown = [pid for pid in picks["keep"] + [r["prompt_id"] for r in picks["reject"]] if pid not in prompts]
    if unknown:
        raise ValueError("picks name prompts that are not in this run: " + ", ".join(unknown))
    pos = [{"prompt_id": pid, "scenario": prompts[pid]["scenario"], "variation": prompts[pid]["variation"]}
           for pid in picks["keep"]]
    neg = [{"prompt_id": r["prompt_id"], "scenario": prompts[r["prompt_id"]]["scenario"],
            "variation": prompts[r["prompt_id"]]["variation"], "reason": r.get("reason", "")}
           for r in picks["reject"]]
    fb = {"run_id": picks["run_id"], "positive": pos, "negative": neg}
    save(fb, run_dir / "feedback.json")
    return fb


def stats(runs_dir, target=TARGET_KEEPERS, cap=RUN_CAP):
    runs, total, done, reason, needed = [], 0, False, None, None
    for rd in _run_dirs(runs_dir):
        picks = load(rd / "picks.json")
        kept, reviewed = len(picks["keep"]), len(picks["keep"]) + len(picks["reject"])
        total += kept
        runs.append({"run_id": picks["run_id"], "kept": kept, "reviewed": reviewed,
                     "keep_rate": round(kept / reviewed, 4) if reviewed else 0.0, "total_keepers": total})
        if not done and (total >= target or len(runs) >= cap):
            done, needed = True, len(runs)
            reason = "target" if total >= target else "run cap"
    return {"runs": runs, "total_keepers": total, "target": target, "run_cap": cap,
            "done": done, "runs_needed": needed, "stop_reason": reason}


def animate_list(runs_dir, max_clips=MAX_CLIPS, fmt="9:16"):
    keepers, marked = [], []
    for rd in _run_dirs(runs_dir):
        picks = load(rd / "picks.json")
        keepers += [(rd, pid) for pid in picks["keep"]]
        marked += [(rd, pid) for pid in picks.get("video", []) if pid in picks["keep"]]
    needs = not marked or len(marked) > max_clips
    chosen = marked if not needs else []
    clips = []
    for rd, pid in chosen:
        image = None
        if (rd / "manifest.json").exists():
            row = next((r for r in load(rd / "manifest.json")["rows"] if r["prompt_id"] == pid), None)
            image = str(rd / row["image_path"]) if row else None
        clips.append({"run_id": rd.name, "prompt_id": pid, "image_path": image, "format": fmt})
    return {"clips": clips, "keepers_available": len(keepers), "needs_selection": needs, "max_clips": max_clips}
