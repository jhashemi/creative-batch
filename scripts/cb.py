#!/usr/bin/env python3
"""Command line for the creative-batch skills. Run with -h for the subcommands."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cblib  # noqa: E402


def _print(obj):
    print(json.dumps(obj, indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cb", description="creative-batch pipeline helpers")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("intake", help="read a swipe file folder into references.json")
    s.add_argument("--swipe", required=True)
    s.add_argument("--out", required=True)

    s = sub.add_parser("validate", help="check a pipeline file against its schema and rules")
    s.add_argument("kind", choices=["references", "components", "best-practices", "master", "prompts", "picks", "brief"])
    s.add_argument("path")
    s.add_argument("--brief")

    s = sub.add_parser("lock", help="build the master prompt from best practices and product shots")
    s.add_argument("--best", required=True)
    s.add_argument("--product", required=True)
    s.add_argument("--product-dir", required=True)
    s.add_argument("--rules", default=str(cblib.REFERENCES / "product-rules.md"))
    s.add_argument("--out", required=True)

    s = sub.add_parser("matrix", help="build one prompt per concept and version")
    s.add_argument("--master", required=True)
    s.add_argument("--brief", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--feedback")

    s = sub.add_parser("dryrun", help="plan a run: write its manifest without generating")
    s.add_argument("--prompts", required=True)
    s.add_argument("--run-dir", required=True)
    s.add_argument("--force", action="store_true", help="re-plan even if images are already registered")

    s = sub.add_parser("register", help="link a generated image to its prompt")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--prompt-id", required=True)
    s.add_argument("--image", required=True)
    s.add_argument("--engine", required=True)

    s = sub.add_parser("sheet", help="contact sheet of images that passed the accuracy check")
    s.add_argument("--run-dir", required=True)

    s = sub.add_parser("feedback", help="turn picks.json into feedback for the next run")
    s.add_argument("--run-dir", required=True)

    s = sub.add_parser("stats", help="keep rate per run and progress toward the target")
    s.add_argument("--runs", required=True)

    s = sub.add_parser("animate-list", help="choose up to 10 keepers for video")
    s.add_argument("--runs", required=True)
    s.add_argument("--out", required=True)

    s = sub.add_parser("preflight", help="refuse a live run while prompts hold placeholder or unconfirmed text")
    s.add_argument("--run-dir", required=True)

    a = ap.parse_args(argv)
    try:
        return _run(a)
    except (ValueError, FileNotFoundError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def _run(a):
    if a.cmd == "preflight":
        blockers = cblib.live_blockers(cblib.load(Path(a.run_dir) / "prompts.json"))
        if blockers:
            print("NOT READY for a live run:\n" + "\n".join(blockers))
            return 1
        print(f"{a.run_dir}: ready for a live run")
    elif a.cmd == "intake":
        out = cblib.intake(a.swipe)
        cblib.save(out, a.out)
        print(f"{len(out['references'])} references, {len(out['duplicates'])} duplicates dropped -> {a.out}")
    elif a.cmd == "validate":
        brief = cblib.load(a.brief) if a.brief else None
        errors = cblib.validate(a.kind, cblib.load(a.path), brief=brief)
        if errors:
            print("\n".join(errors))
            return 1
        print(f"{a.path}: valid")
    elif a.cmd == "lock":
        master = cblib.lock(cblib.load(a.best), a.product, a.product_dir, a.rules)
        cblib.save(master, a.out)
        for w in master["warnings"]:
            print("WARNING:", w)
        print(f"master prompt -> {a.out}")
    elif a.cmd == "matrix":
        fb = cblib.load(a.feedback) if a.feedback else None
        doc = cblib.matrix(cblib.load(a.master), cblib.load(a.brief), feedback=fb)
        cblib.save(doc, a.out)
        print(f"{len(doc['prompts'])} prompts -> {a.out}")
    elif a.cmd == "dryrun":
        run_dir = Path(a.run_dir)
        m = cblib.dryrun(cblib.load(a.prompts), run_dir, run_dir.name, force=a.force)
        print(f"{len(m['rows'])} planned images -> {run_dir / 'manifest.json'}")
        for b in m["live_blockers"]:
            print("NOT READY for a live run:", b)
    elif a.cmd == "register":
        row = cblib.register(a.run_dir, a.prompt_id, a.image, a.engine)
        print(f"{row['prompt_id']} -> {row['image_path']}")
    elif a.cmd == "sheet":
        cands = cblib.gate_candidates(a.run_dir)
        path = cblib.contact_sheet(a.run_dir, cands)
        print(f"{len(cands)} images passed the accuracy check -> {path}")
    elif a.cmd == "feedback":
        fb = cblib.feedback(a.run_dir)
        print(f"{len(fb['positive'])} keepers, {len(fb['negative'])} rejects -> {Path(a.run_dir) / 'feedback.json'}")
    elif a.cmd == "stats":
        _print(cblib.stats(a.runs))
    elif a.cmd == "animate-list":
        out = cblib.animate_list(a.runs)
        cblib.save(out, a.out)
        _print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
