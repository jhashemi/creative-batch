---
name: product-lock
description: Merges the winning art-direction components with the product reference shots and product rules into one master prompt, so the product comes out right in every image. Use after social-best-practices, or when product shots or product rules change.
---

# Product lock

Product accuracy is the one hard gate in this pipeline, so the product goes into every prompt with its rules spelled out.

1. Check `references/product-rules.md` with the person before the first run. Any rule still marked [TO CONFIRM] is printed as a warning by the script below. Do not invent rules; ask.
2. Run:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py lock --best <run folder>/best-practices.json \
     --product "<product name>" --product-dir <product shots folder> \
     --rules ${CLAUDE_PLUGIN_ROOT}/references/product-rules.md --out <run folder>/master.json
   ```

3. Validate. This confirms every product rule and every product reference image appears in the master prompt:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py validate master <run folder>/master.json
   ```

4. Show the person the master prompt text before going on.
