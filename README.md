# creative-batch

A Claude plugin that batch-produces social ad stills and short-form video from three inputs: a swipe file of reference images, the product's own photos, and scenarios written in plain words. It was built from Larry's description of how he makes Grip Guard creative, first by hand in Weavy.

The pipeline does the volume. A person makes every taste call. The only thing it checks automatically is whether the product is shown correctly.

## How a run goes

1. **`/brief <brief.json>`** reads the swipe file, breaks each reference into prompt components, keeps the ones that work for social, locks in the product and its rules, and writes one prompt per concept and version. Ten concepts with five versions each gives 50 prompts.
2. **`/batch <run id>`** generates the images. Add `--dry-run` to plan the run without generating anything.
3. **`/pick <run id>`** removes images where the product is wrong, shows the rest on a contact sheet, and records which ones you keep. Your picks steer the next run. Rerun until you have about 20 keepers, or stop after 10 runs.
4. **`/animate`** turns up to 10 of your keepers into vertical short-form clips.

## Try it

Start Claude Code with the plugin loaded for one session:

```
claude --plugin-dir <path to this folder>
```

Then run `/brief examples/grip-guard.brief.json`.

## What is in the folder

| Folder | What it holds |
| --- | --- |
| `skills/` | The eight steps, one skill each |
| `commands/` | `/brief`, `/batch`, `/pick`, `/animate` |
| `agents/` | `accuracy-checker`, which judges product accuracy and nothing else |
| `references/` | Editable rules: social best practices, product rules, version variations, the emotional arc |
| `schemas/` | The shape of every file the pipeline passes between steps |
| `scripts/` | `cb.py`, the command line the skills call, and `cblib.py` behind it |
| `examples/` | The Grip Guard brief and a sample dry run |
| `tests/` | Tests T1 to T13, fixtures, and `test-report.md` |
| `build-log.md` | How this was built, what broke, and what is still open |

## Before the first live run

Several things need Larry's input. Each is marked [TO CONFIRM] where it lives:

- His real swipe file, product photos, and a labeled set of 10 right and 10 wrong renders for the accuracy test.
- The product rules in `references/product-rules.md` (which finger, colorways, logo placement).
- The image engine: Weavy needs an API or connector. Until then the plugin uses the image-generation agent.
- The video tool for `/animate`.
- A Grip Guard brand voice guide, if one exists.
- The concepts. The example brief has three of Larry's own scenarios and seven placeholders.
- The target formats. The example uses 4:5 and 9:16.

## Running the tests

```
python3 tests/make_report.py
```

This runs every test and rewrites `tests/test-report.md` from the results. It needs Python 3 with Pillow, jsonschema and pytest. Tests that need something not yet available are reported as BLOCKED, never as passed.
