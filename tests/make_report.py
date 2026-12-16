"""Runs the test suite and writes tests/test-report.md from the results.

Nothing in the report is typed by hand: every row comes from the test run.
Usage: python3 tests/make_report.py
"""
import datetime
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
XML = ROOT / "tests" / ".results.xml"
OUT = ROOT / "tests" / "test-report.md"


def main():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={XML}", "tests"],
                       cwd=ROOT, capture_output=True, text=True)
    cases = []
    for tc in ET.parse(XML).getroot().iter("testcase"):
        props = {p.get("name"): p.get("value") for p in tc.iter("property")}
        if tc.find("failure") is not None or tc.find("error") is not None:
            node = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
            result, note = "FAIL", (node.get("message") or "").splitlines()[0][:200]
        elif tc.find("skipped") is not None:
            msg = tc.find("skipped").get("message") or ""
            result = "BLOCKED" if "BLOCKED:" in msg else "SKIPPED"
            note = msg.split("BLOCKED:", 1)[-1].strip()
        else:
            result, note = "PASS", props.get("evidence", "")
        tid = props.get("test_id", "?")
        cases.append((int(tid[1:]) if tid[1:].isdigit() else 99, tid, props.get("check", tc.get("name")),
                      props.get("scope", "full"), result, note))
    cases.sort(key=lambda c: c[0])
    counts = {k: sum(1 for c in cases if c[4] == k) for k in ("PASS", "FAIL", "BLOCKED", "SKIPPED")}
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Test report",
        "",
        f"Generated {stamp} by `tests/make_report.py` from a live pytest run. Python {sys.version.split()[0]}.",
        "",
        f"**{counts['PASS']} passed, {counts['FAIL']} failed, {counts['BLOCKED']} blocked.**",
        "",
        "Blocked means the test needs something this build did not have: Larry's real files, an image engine,",
        "a video tool, a brand voice guide, or Larry himself. Blocked tests are not passes. They are written",
        "and will run as soon as their inputs exist.",
        "",
        "Scope says what a pass covers. \"full\" means the test checks the real thing. Anything else (placeholder",
        "images, stand-in images, mechanism only, validator only) means the code path works, but the result still",
        "needs Larry's real material to count as validated.",
        "",
        "| Test | What it checks | Scope | Result | Evidence or reason |",
        "| --- | --- | --- | --- | --- |",
    ]
    for _, tid, check, scope, result, note in cases:
        lines.append(f"| {tid} | {check} | {scope} | {result} | {note.replace('|', '/')} |")
    lines += [
        "| V1 | Larry reviews the run log and contact sheets and signs off in his own words | human | NOT DONE | "
        "Waiting on Larry. Never marked passed on his behalf. |",
        "",
        "## Raw pytest summary",
        "",
        "```",
        r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "(no output)",
        "```",
        "",
    ]
    OUT.write_text("\n".join(lines))
    XML.unlink(missing_ok=True)
    print(f"{counts} -> {OUT}")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
