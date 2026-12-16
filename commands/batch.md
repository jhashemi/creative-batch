---
description: Run a batch of prompts through the image engine, or plan it with --dry-run
argument-hint: <run id> [--dry-run]
---

Run the batch-generate skill for run `$1`. If the arguments include `--dry-run`, write the manifest only and stop.

When the run finishes, report how many images were generated out of how many prompts, and say that `/creative-batch:pick` opens the review.
