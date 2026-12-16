---
name: still-to-video
description: Turns up to 10 of the person's favorite keepers into short-form vertical video clips. Use when someone asks to animate keepers or make short-form video from a run.
---

# Still to video

1. Build the list:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py animate-list --runs runs --out animate.json
   ```

   It uses the keepers the person marked under `video` in their picks. If they marked none, or more than 10, it sets `needs_selection` and you ask them to choose up to 10.
2. Animate each still with the video tool. Which tool is still [TO CONFIRM]; until it is known, stop here and say so. Default format: 9:16.
3. After rendering, show the person every clip. They confirm the product reads correctly in each one. Record their answer next to the clip.
