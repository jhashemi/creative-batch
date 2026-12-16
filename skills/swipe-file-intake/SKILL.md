---
name: swipe-file-intake
description: Reads a swipe file (a folder of about 20 reference images that set the look and feel) and writes references.json with one tagged record per image. Use at the start of a creative-batch brief, or when someone points at a folder of reference images to work from.
---

# Swipe file intake

The swipe file sets the look and feel for the whole run. This step only records what is there. It does not judge it.

1. Find the folder. Use `swipe_dir` from the brief. If the images live in a connected app (Drive, Dropbox), download them into the run folder first with that connector. Which app holds Larry's swipe file is still [TO CONFIRM].
2. Run:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py intake --swipe <folder> --out <run folder>/references.json
   ```

   This gives each image an id, its path, its size and a content hash, drops exact duplicates, and adds automatic tags: orientation, nearest common aspect ratio, dominant color.
3. Look at each image and add up to five visual tags of your own to its `tags` list: style, setting, mood, era. Short and literal, for example `street style`, `golf course`, `late afternoon`.
4. Validate:

   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cb.py validate references <run folder>/references.json
   ```

Tell the person how many images were read and how many duplicates were dropped.
