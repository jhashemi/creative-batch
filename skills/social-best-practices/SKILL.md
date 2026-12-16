---
name: social-best-practices
description: Scores the deconstructed components against the social ad and organic post rule file, keeps the winners and gives a one-line reason for every keep and drop. Use after prompt-deconstruct, or when someone asks which parts of the references work for social.
---

# Social best practices

Input: `components.json` and `references/social-rules.md` (an editable rule file). Output: `best-practices.json`.

1. Read the rule file. Rules are numbered; cite them by number.
2. Go category by category (composition, pose, lighting, styling, setting, camera). Merge near-duplicate values from different references into one value and list every source reference id.
3. Keep a value when it serves the rules and the look the swipe file sets. Drop it when it breaks a rule or fights the product. Every keep and every drop gets a one-line `reason` that cites a rule number.
4. Keep at least one value in every category. Prefer the unusual over the safe: a pose nobody expects beats a standard product hold, as long as the product still reads.

Write the file in the shape of `schemas/best-practices.schema.json`, then validate:

```
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py validate best-practices <run folder>/best-practices.json
```

The validator refuses a file with an empty category or a missing reason.
