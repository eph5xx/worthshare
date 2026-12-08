---
name: post-studio
description: >-
  Use when the user wants to review, edit, copy, or publish their drafted X and
  LinkedIn posts in a clean local HTML studio (~/.worthshare/studio.html) built
  from ~/.worthshare/drafts/YYYY-MM-DD.json.
---

# Post Studio

Compile the latest (or specified) `worthshare` drafts JSON into a self-contained local HTML wall of posts: a warm limewash masonry gallery showing your X and LinkedIn drafts at a glance, with authentic platform icons and brand colors, live character and LinkedIn hook checks, drag-and-drop / paste image attachments, a click-to-open focus editor with collapsible receipts, one-click X and LinkedIn publish actions, and JSON review-log export.

---

## Steps

1. **Locate drafts JSON:** Use the file the user named, or let the builder automatically pick the latest `*.json` in `~/.worthshare/drafts/` (or repo-local `.worthshare/drafts/`).
2. **Build & open the HTML studio:** Run the bundled zero-dependency script (resolve path relative to this skill directory):

   ```bash
   python3 scripts/build_studio.py --open
   ```

   Pass `--input <path>` or `--output <path>` if the user wants a specific batch or output location.
3. **Report back concisely:** Share the path to the generated `studio.html`, how many drafts were loaded (and the X / LinkedIn split), and remind the user they can filter by platform, drag-and-drop or click to attach images to any post, click any card to open the focus editor, post directly to X or LinkedIn, and export the review log when finished.
