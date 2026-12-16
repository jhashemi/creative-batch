"""Plant one bug at a time in a copy of the plugin and see whether the tests catch it.

Usage: python3 tests/mutation_check.py   (exit code 1 if any planted bug is missed)
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
WORK = Path(tempfile.gettempdir()) / "creative-batch-mutation"

M = [
    ("voice line dropped from prompts", "scripts/cblib.py",
     'f"Voice and tone: {voice}",', ''),
    ("last product rule left out of master", "scripts/cblib.py",
     'lines += [f"{i}. {rule}" for i, rule in enumerate(rules, start=1)]',
     'lines += [f"{i}. {rule}" for i, rule in enumerate(rules[:-1], start=1)]'),
    ("product images left out of master", "scripts/cblib.py",
     '+ ", ".join(Path(r).name for r in refs) + ".",', '+ ".",'),
    ("duplicates not dropped at intake", "scripts/cblib.py",
     "        if digest in seen:\n            dups.append(str(path))\n            continue\n", ""),
    ("every version gets the same variation", "scripts/cblib.py",
     "variation = variations[v - 1]", "variation = variations[0]"),
    ("dry run marks rows generated", "scripts/cblib.py",
     '"status": "planned"', '"status": "generated"'),
    ("register accepts unknown prompt ids", "scripts/cblib.py",
     '        raise ValueError(f"prompt id {prompt_id} is not in this run")', "        return None"),
    ("gate lets failed images through", "scripts/cblib.py",
     '        if result["pass"]:', "        if True:"),
    ("gate accepts results with no reason", "scripts/cblib.py",
     '            raise ValueError(f"{row[\'prompt_id\']}: accuracy result has no reason")', "            pass"),
    ("feedback drops rejects", "scripts/cblib.py",
     '    fb = {"run_id": picks["run_id"], "positive": pos, "negative": neg}',
     '    fb = {"run_id": picks["run_id"], "positive": pos, "negative": []}'),
    ("stop rule ignores the run cap", "scripts/cblib.py",
     "(total >= target or len(runs) >= cap)", "(total >= target)"),
    ("stop rule needs more than 20, not 20", "scripts/cblib.py",
     "(total >= target or", "(total > target or"),
    ("video list cap removed", "scripts/cblib.py",
     "len(marked) > max_clips", "len(marked) > 99"),
    ("best-practices empty category allowed", "scripts/cblib.py",
     "                errors.append(f\"no kept value for category '{cat}'\")", "                pass"),
    ("prompt count not checked against brief", "scripts/cblib.py",
     '                errors.append(f"expected {expected} prompts, found {len(prompts)}")', "                pass"),
    ("default arc always first stage", "scripts/cblib.py",
     'arc[math.floor(i * len(arc) / len(concepts))]', "arc[0]"),
    ("duplicate prompt ids allowed", "scripts/cblib.py",
     '            errors.append("duplicate prompt ids")', "            pass"),
    ("a kept-and-rejected pick allowed", "scripts/cblib.py",
     '            errors.append("a prompt is both kept and rejected, or listed twice")', "            pass"),
    ("components: one record per reference not enforced", "scripts/cblib.py",
     '            errors.append("more than one record for the same reference")', "            pass"),
    ("run folders read in plain name order again", "scripts/cblib.py",
     "key=run_key)", ")"),
    ("feedback cap removed", "scripts/cblib.py",
     'for k in feedback["positive"])[:cap]', 'for k in feedback["positive"])'),
    ("feedback stops merging duplicate reasons", "scripts/cblib.py",
     'reasons = _dedupe(n.get("reason", "") for n in feedback["negative"])[:cap]',
     'reasons = [n.get("reason") or "no reason given" for n in feedback["negative"]]'),
    ("preflight never blocks", "scripts/cblib.py",
     'LIVE_BLOCKERS = ["to confirm", "placeholder"]', "LIVE_BLOCKERS = []"),
    ("re-plan guard removed", "scripts/cblib.py",
     "    if old.exists() and not force:", "    if False:"),
    ("CLI shows tracebacks again", "scripts/cb.py",
     "    except (ValueError, FileNotFoundError, KeyError, json.JSONDecodeError) as e:",
     "    except ZeroDivisionError as e:"),
    ("a skill loses its description", "skills/product-lock/SKILL.md",
     "description: Merges", "summary: Merges"),
    ("a command points at no skill", "commands/animate.md",
     "Run the still-to-video skill", "Run the video step"),
]

caught, missed = [], []
for name, rel, old, new in M:
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    f = WORK / rel
    text = f.read_text()
    assert text.count(old) == 1, f"mutation anchor not unique or missing: {name}"
    f.write_text(text.replace(old, new))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                       cwd=WORK, capture_output=True, text=True, timeout=300)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
    (caught if r.returncode != 0 else missed).append((name, last))

print(f"CAUGHT {len(caught)} of {len(M)}")
for n, l in caught:
    print("  caught:", n, "|", l)
for n, l in missed:
    print("  MISSED:", n, "|", l)

sys.exit(1 if missed else 0)
