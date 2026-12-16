# Sample run (dry run)

This is a dry run of the Grip Guard brief, made with the command line on placeholder images. It shows the files a run produces and what a finished prompt looks like.

| File | Made by | Notes |
| --- | --- | --- |
| `references.json` | `cb.py intake` | 20 placeholder references with automatic tags |
| `best-practices.json` | hand-written sample | In a real run Claude writes this from the swipe file. This one is drawn from the poses and look Larry described. |
| `master.json` | `cb.py lock` | Prints 3 warnings: the product rules still marked [TO CONFIRM] |
| `prompts.json` | `cb.py matrix` | 50 prompts: 10 concepts x 5 versions |
| `runs/r1/manifest.json` | `cb.py dryrun` | 50 planned images, none generated. Marked `live_ready: false`: every prompt still carries unconfirmed product rules, and 35 carry placeholder scenarios. `cb.py preflight` refuses a live run until those are filled in. |

Not in this sample, and why:

- **Generated images and a contact sheet:** no image engine was connected for this build.
- **Keepers:** only Larry picks keepers. None were made up.
