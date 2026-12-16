# Test report

Generated 2026-12-16 03:43 UTC by `tests/make_report.py` from a live pytest run. Python 3.13.18.

**17 passed, 0 failed, 8 blocked.**

Blocked means the test needs something this build did not have: Larry's real files, an image engine,
a video tool, a brand voice guide, or Larry himself. Blocked tests are not passes. They are written
and will run as soon as their inputs exist.

Scope says what a pass covers. "full" means the test checks the real thing. Anything else (placeholder
images, stand-in images, mechanism only, validator only) means the code path works, but the result still
needs Larry's real material to count as validated.

| Test | What it checks | Scope | Result | Evidence or reason |
| --- | --- | --- | --- | --- |
| T1 | Plugin passes the official Claude plugin validator | full | PASS | claude plugin validate exit code 0: √ Validation passed |
| T1 | All 8 skills exist, each SKILL.md names itself and has a description | full | PASS | 8 skills: swipe-file-intake, prompt-deconstruct, social-best-practices, product-lock, scenario-matrix, batch-generate, selection-gate, still-to-video |
| T1 | All 4 commands exist and each one names a real skill | full | PASS | /brief, /batch, /pick, /animate each resolve to a skill; accuracy-checker agent present |
| T1 | House rule: no em dashes in any doc, skill, script or config | full | PASS | 0 files with em dashes |
| T2 | Intake returns exactly 20 records, no duplicates, each with tags | placeholder images | PASS | 20 records, 20 unique hashes, tags e.g. ['portrait', 'aspect 4:5', 'color green']; a planted duplicate was dropped |
| T3 | Components validator accepts a complete record and refuses one missing a field | validator only | PASS | sample passes; with pose removed: 0/components: 'pose' is a required property |
| T3 | Deconstruct returns every field for every image of Larry's swipe file | full | BLOCKED | needs Larry's real swipe file. Deconstruction is Claude reading each image, so placeholder tiles would prove nothing |
| T4 | Validator enforces at least one keep per category and a reason on every keep and drop | validator only | PASS | sample passes; an empty category and a blank reason are both refused |
| T4 | Best-practices skill keeps and drops components from Larry's swipe file with reasons | full | BLOCKED | needs the deconstructed components from Larry's real swipe file (T3) |
| T5 | Every master prompt contains the product reference and every product rule | placeholder product shots | PASS | 5 rules and 3 product images all present; 3 rules flagged as unconfirmed |
| T6 | 10 concepts x 5 versions gives exactly 50 unique prompts with every required field | full | PASS | 50 prompts, 50 unique ids and texts, 5 distinct variations per concept, scenarios kept word for word |
| T7 | Dry run writes a 50-row manifest | full | PASS | manifest.json with 50 planned rows, prompts.json copied into the run folder |
| T7 | Saved images are linked to their prompts (1 concept x 5) | stand-in images, mechanism only | PASS | 5 images registered, each tied to its prompt by id and prompt hash; an unknown prompt id is refused |
| T7 | A live run of 1 concept x 5 generates 5 real images | full | BLOCKED | no image engine is connected here. Weavy has no confirmed API or connector, and a live Grip Guard test needs Larry's real product shots so accuracy can be judged |
| T8 | Gate removes failed images, requires a reason on every result, builds the contact sheet | mechanism only | PASS | 2 of 5 failed renders removed, 3 shown on the contact sheet; a result with no reason is refused |
| T8 | Accuracy checker catches at least 9 of 10 wrong renders and rejects at most 1 of 10 good ones | full | BLOCKED | needs Larry's labeled golden set (10 right, 10 wrong renders) and his confirmed product rules |
| T9 | Run 2's prompts carry run 1's keepers as positive and rejects as negative examples | stand-in picks | PASS | all 50 run-2 prompts include both keepers' directions and the reject reason; a pick for an unknown id is refused |
| T10 | Every scenario prompt carries the brand voice block | structural check | PASS | voice block present in all 50; a prompt without it is refused |
| T10 | Every scenario prompt passes the brand-voice plugin's check | full | BLOCKED | needs a Grip Guard brand voice guide for the brand-voice plugin to judge against |
| T11 | Keep rate is logged per run and the loop stops at 20 keepers or 10 runs | simulated picks, mechanism only | PASS | 4 simulated runs: keep rates 8%, 14%, 10%, 12%, stopped at 22 keepers; 10 thin runs stop on the run cap |
| T11 | Full Grip Guard run with Larry picking until 20 keepers or 10 runs | full | BLOCKED | no image engine is connected here. Weavy has no confirmed API or connector, and a live Grip Guard test needs Larry's real product shots so accuracy can be judged; Larry also has to make the picks |
| T12 | Video list takes at most 10 keepers, 9:16, and asks when the choice is unclear | mechanism only | PASS | 10 marked keepers become 10 vertical clips; none marked, or 12 marked, asks the person to choose |
| T12 | Ten keepers become ten short-form clips with the product accurate in each | full | BLOCKED | the video tool is not confirmed yet, and Larry has to check each clip |
| T13 | A second product brief runs end to end with no code changes | dry run with placeholder product | PASS | 12 references, new product and rules, 4 concepts x 3 versions = 12 planned images, same code |
| T13 | The second product brief also runs live | full | BLOCKED | no image engine is connected here. Weavy has no confirmed API or connector, and a live Grip Guard test needs Larry's real product shots so accuracy can be judged |
| V1 | Larry reviews the run log and contact sheets and signs off in his own words | human | NOT DONE | Waiting on Larry. Never marked passed on his behalf. |

## Raw pytest summary

```
17 passed, 8 skipped, 25 warnings in 0.49s
```
