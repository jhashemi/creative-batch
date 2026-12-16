# Build log

Written in past tense, as the build prompt asked. Everything here happened in this build on 2026-12-15. Nothing in it is projected or assumed.

## What was built, in order

1. **Structure first.** The plugin manifest, the eight skills in run order, the four commands, the `accuracy-checker` agent, the editable rule files in `references/`, and a JSON schema for every file the steps hand to each other.
2. **Tests before code.** Tests T1 to T13 were written next, with placeholder fixtures, before any pipeline code existed. Every test that needs Larry's files, an image engine, a video tool or a model's judgment was written to report BLOCKED with its reason, never to pass.
3. **First test run: failed, as expected.** Collection stopped with `No module named 'cblib'`. There was no pipeline code yet.
4. **Pipeline code.** `scripts/cblib.py` holds the deterministic parts: intake, validation, product lock, the scenario matrix, run planning, linking images to prompts, the accuracy gate, the contact sheet, feedback, run stats and the video list. `scripts/cb.py` is the command line the skills call.
5. **Second test run: 16 passed, 8 blocked, 1 failed.** The em-dash check failed on its own test file, because the character it searches for was written into the test literally. Fixed by building the character from its code point. The same run warned that a Pillow call used for color tags will be removed in Pillow 14; it was replaced.
6. **Third test run: 17 passed, 8 blocked, 0 failed.**
7. **Official validator.** `claude plugin validate` passed. Its directory checks flagged a missing README (written), a missing LICENSE (left for the owner to choose) and no icon (not needed for private use).
8. **Sample dry run, and a design flaw it exposed.** Running the Grip Guard brief through the command line showed a real problem in the prompts. Both swipe-file poses went into every prompt as art direction, and version 1's variation named a specific pose. So the action scene, "one person swinging their golf club", was told to stand with legs crossed and the club over the shoulder. Fixed in two places: swipe-file poses became "pose ideas, use only where they fit the scene", and version 1 now asks for "an unexpected but natural pose for this scene". All tests still passed after the fix.
9. **Report.** `tests/make_report.py` runs the suite and writes `tests/test-report.md` from the results, so the report cannot drift from what actually ran.

## Choices made without Larry's input

Where the brief did not say how something worked, the simplest option that passes the tests was used. All of these are editable.

- Starter social rules in `references/social-rules.md`, written for this build.
- Five version variations and a four-stage default emotional arc, drawn from what Larry said he looks for.
- Product rules for Grip Guard as a template, with three rules marked [TO CONFIRM].
- The example brief uses Larry's three scenarios from the recording (friends laughing, the swing, talking to the phone) plus seven placeholders.
- Formats 4:5 and 9:16; engine set to the image-generation agent.
- Accuracy thresholds of 9 of 10 wrong renders caught and at most 1 of 10 good ones rejected, as the build prompt proposed.
- Stop rule of about 20 keepers or 10 runs, from Larry's own numbers.

## Still open [TO CONFIRM]

- Larry's swipe file, product photos and a labeled golden set.
- Product rules: which finger, colorways, logo placement.
- Where the swipe file lives, which decides the connector.
- Whether Weavy has an API or connector.
- The video tool.
- A Grip Guard brand voice guide.
- The real concepts for the seven placeholder slots.
- The plugin name, and a license if it will ever be shared.
- Larry's sign-off (V1).

## Not yet validated

17 tests pass, but most of them prove the plumbing on placeholders, not the creative on real material. The report marks the scope of every pass. Live generation, the accuracy checker on real renders, the brand voice judgment, video and Larry's sign-off are all still ahead.
