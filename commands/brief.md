---
description: Start a creative-batch brief from a brief file - swipe file, deconstruction, best practices, product lock and the prompt matrix
argument-hint: <path to brief.json> [run id]
---

Set up a new creative batch from the brief at `$1`. Use run id `$2`, or today's date if none is given.

Run these skills in order, stopping to show the person anything a skill says to show them:

1. swipe-file-intake
2. prompt-deconstruct
3. social-best-practices
4. product-lock (show the master prompt)
5. scenario-matrix

Finish with a one-line summary: how many references were read, and how many prompts are ready. Then say that `/creative-batch:batch` runs them.
