---
name: prompt-deconstruct
description: Reverse-engineers each swipe-file reference into the prompt that would recreate it, then splits that prompt into components (composition, pose, lighting, styling, setting, camera). Use after swipe-file-intake, or when someone asks to deconstruct reference images into prompts.
---

# Prompt deconstruct

Input: `references.json` from swipe-file-intake. Output: `components.json`, one record per reference.

For each reference, open the image and write:

- `recreate_prompt`: the prompt that would recreate this image as closely as possible.
- `components`: one or two plain sentences for each of these six fields:
  - `composition`: framing, where the subject sits, negative space
  - `pose`: what the body is doing, and anything unusual about it
  - `lighting`: source, direction, time of day, quality
  - `styling`: wardrobe, color, props
  - `setting`: place and background
  - `camera`: angle, distance, lens feel, candid or posed

Rules:

- Describe what is in the frame. Do not rate how attractive anyone is. The person reviewing judges composition, not looks.
- Unusual poses are the most valuable thing to capture. Name them exactly (legs crossed with the club over the shoulder, hands behind the back holding a phone).
- Every field is required. If a field truly does not apply, say what is there instead (for example, "plain studio background").

Write the file as a JSON list in the shape of `schemas/components.schema.json`, then validate:

```
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py validate components <run folder>/components.json
```
