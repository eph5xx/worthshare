---
name: post-studio
description: >-
  Use when the user wants to review, edit, copy, or publish their drafted X and
  LinkedIn posts in a clean local HTML studio (~/.worthshare/studio.html) built
  from ~/.worthshare/drafts/YYYY-MM-DD.json.
---

# Post Studio

Compile the latest (or specified) `worthshare` drafts JSON into a clean, self-contained local HTML review desk where the user can edit inline, check character/fold counts, inspect source facture receipts, copy or open X/LinkedIn compose in one click, and export a review metrics log.

---

## Steps

1. **Locate drafts JSON:** Use the file the user named, or let the builder automatically pick the latest `*.json` in `~/.worthshare/drafts/` (or repo-local `.worthshare/drafts/`).
2. **Build & open the HTML studio:** Run the bundled zero-dependency script (resolve path relative to this skill directory):

   ```bash
   python3 scripts/build_studio.py --open
   ```

   Pass `--input <path>` or `--output <path>` if the user wants a specific batch or output location.
3. **Report back concisely:** Share the path to the generated `studio.html`, how many drafts were loaded, and remind the user they can edit inline (auto-saved locally), verify source receipts in each card's drawer, post directly to X / LinkedIn, and click **Export review log (JSON)** afterward if they want to track pick rate and edit distance.
