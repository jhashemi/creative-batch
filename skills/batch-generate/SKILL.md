---
name: batch-generate
description: Sends every prompt in prompts.json to the image engine and saves each image next to its prompt and run id, with a dry-run mode that plans the run without generating. Use after scenario-matrix, or when someone asks to run, rerun or dry-run a batch.
---

# Batch generate

1. Plan the run (always, even before a live run):

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py dryrun --prompts <run folder>/prompts.json --run-dir runs/<run id>
   ```

   This writes `runs/<run id>/manifest.json`: one row per prompt with its planned image path and status `planned`.
2. Before any live run, check that no placeholder or unconfirmed text would reach the image engine:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py preflight --run-dir runs/<run id>
   ```

   If it says NOT READY, stop and tell the person what is still unconfirmed. Do not generate.

3. Live run. Use the engine named in the brief's `engine` field:
   - `weavy`: needs a Weavy API or connector. Not available yet [TO CONFIRM]. Stop and say so.
   - `agent`: dispatch the image-generation agent once per prompt, with the prompt text exactly as written and the product reference images attached. Save the result at the row's planned `image_path`.
4. After each image is saved, link it to its prompt:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py register --run-dir runs/<run id> --prompt-id <id> --image <path> --engine <engine>
   ```

Never change a prompt's text at generation time. If an engine rewrites prompts on its own, note that in the run folder.
