---
name: scenario-matrix
description: Turns plain-language scenarios into one prompt per concept and version (default 10 concepts x 5 versions = 50), each carrying the art direction, the brand voice and tone, and its place in the emotional arc. Use after product-lock, or when someone writes new scenarios or reruns a batch with feedback.
---

# Scenario matrix

Input: `master.json`, the brief (`brief.json`) and, on a rerun, `feedback.json` from the selection gate. Output: `prompts.json`.

1. The brief holds the concepts. Each concept is a scenario in the person's own words, such as "four friends having fun, laughing on the golf course, very lifestyle" or "one person swinging a golf club, an action shot". Do not rewrite their words; the script keeps them as written.
2. Voice and tone: if the brand has a written voice guide, run the brand-voice plugin's voice check over the brief's `voice` block first. Whether a Grip Guard voice guide exists is [TO CONFIRM].
3. Run:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py matrix --master <run folder>/master.json --brief <brief.json> \
     --out <run folder>/prompts.json [--feedback <previous run>/feedback.json]
   ```

   Each version of a concept gets a different variation directive from `references/variations.md`, so the five versions differ on purpose. Concepts without an `arc` value get one from `references/arc.md` by their order.
4. Validate. This checks the count, that no two prompts match, the required fields, and that every prompt carries its voice block:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py validate prompts <run folder>/prompts.json --brief <brief.json>
   ```
