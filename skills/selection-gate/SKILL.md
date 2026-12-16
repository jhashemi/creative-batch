---
name: selection-gate
description: Runs the product accuracy check on a finished batch, shows the person a contact sheet of what passed, records their keep and reject picks, and turns those picks into feedback for the next run. Use after batch-generate, or when someone asks to review, pick or rerun.
---

# Selection gate

The pipeline never decides taste. It only removes images where the product is wrong. Every other call is the person's.

1. Accuracy pre-check. Dispatch the `accuracy-checker` agent over the run's generated images, with `references/product-rules.md` and the product shots. It writes `runs/<run id>/accuracy.json`. Every rejection carries a reason.
2. Contact sheet of the images that passed:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py sheet --run-dir runs/<run id>
   ```

3. Show the person `contact-sheet.png`. Ask which to keep and which to reject. A reason for a reject is welcome but optional. Do not rank, recommend or pre-select by taste. Do not comment on how attractive anyone is.
4. Save their answer as `runs/<run id>/picks.json` (shape: `schemas/picks.schema.json`). If they mark keepers for video, list those under `video`.
5. Turn the picks into feedback for the next run, and report progress:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py feedback --run-dir runs/<run id>
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py stats --runs runs
   ```

   `stats` gives the keep rate per run and the total keepers. Stop when the person has about 20 keepers, or after 10 runs, whichever comes first, unless they say otherwise. To rerun, go back to scenario-matrix with `--feedback`.
