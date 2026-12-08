---
name: post-drafting
description: >-
  Use when the user wants to draft X (single posts or short threads) and
  LinkedIn posts grounded in mined facture cards (~/.worthshare/facture/),
  their creator context (~/.worthshare/context.md), and optionally today's
  social-trends snapshot. Saves drafts to ~/.worthshare/drafts/YYYY-MM-DD.json.
---

# Post Drafting

Turn real mined **facture** into sharp, human X and LinkedIn posts — strictly grounded in actual receipts, matching the user's voice, with zero AI slop.

---

## Steps

### 1. Gather Inputs
Read:
1. **Creator context:** `.worthshare/context.md` or `~/.worthshare/context.md` (voice, language, audience, banned clichés, privacy boundaries).
2. **Mined facture:** The facture file the user named, or the latest file in `~/.worthshare/facture/`.
   - If the user selected specific card IDs (e.g., `F1, F3`) or added a personal take, prioritize those.
   - Otherwise pick the top 3–4 strongest cards.
3. **Trends snapshot (optional):** Check `~/.worthshare/trends/` for a recent snapshot (last 3 days). Use it lightly for rhythm, hook shape, or timely framing — never force an unrelated trend onto a story.

### 2. Grounding & Anti-Slop Rules
- **Receipts are law:** Every specific metric, bug, tool, or outcome must come from the facture card or what the user explicitly told you. Never invent percentages, hours spent, or dramatic backstories.
- **Lead with the sharpest concrete detail:** Open with the weird bug, surprising number, real trade-off, or blunt observation — not throat-clearing (*"In today's fast-paced AI world..."*).
- **Kill AI/LinkedIn clichés:** No *"Game changer"*, *"I spent X hours so you don't have to"*, *"Here are 5 lessons 🧵👇"*, *"Let that sink in"*, or fake-humble storytelling.
- **Respect platform gravity:**
  - **X (`single`):** Punchy, tight, ≤ 280 characters (ideally 160–260 so it breathes). One sharp insight + one concrete receipt.
  - **X (`thread`):** Only when a story genuinely earns 2–4 posts. Each post ≤ 280 chars; post 1 must stand on its own without clickbait.
  - **LinkedIn (`post`):** Clear opening 2 lines before the ~210-char *"See more"* fold, short readable paragraphs, concrete technical/product substance, ~700–1,400 chars, ending cleanly without cringey engagement-bait questions.
- **Privacy check:** Honor the privacy notes on each facture card and `context.md`.

### 3. Draft the Batch
For the selected facture cards, produce a focused batch (typically **4–6 drafts total** across X and LinkedIn — e.g., 1 X + 1 LinkedIn per top story, or 2 contrasting angles for a standout story).

### 4. Save Structured JSON + Readable Markdown
Create `~/.worthshare/drafts/` if needed and write:

1. **`~/.worthshare/drafts/YYYY-MM-DD.json`** (exact schema consumed by `post-studio`):

```json
{
  "generated_at": "YYYY-MM-DDTHH:MM:SSZ",
  "facture_file": "~/.worthshare/facture/YYYY-MM-DD.md",
  "trends_file": "~/.worthshare/trends/YYYY-MM-DD.md",
  "drafts": [
    {
      "id": "D1",
      "platform": "x",
      "format": "single",
      "facture_id": "F1",
      "facture_title": "Short title from facture card",
      "angle": "1-line explanation of the framing used",
      "receipts": [
        "Exact receipt 1 from facture",
        "Exact receipt 2 from facture"
      ],
      "content": "Exact draft text for single X post or LinkedIn post.",
      "thread_posts": [],
      "media_idea": "Optional screenshot, terminal snippet, or diff idea",
      "privacy_note": "Public-safe",
      "status": "draft"
    }
  ]
}
```

- For X threads (`"format": "thread"`), populate `"thread_posts"` with an array of 2–4 strings (each ≤ 280 chars) and set `"content"` to the posts joined with `\n\n---\n\n`.
- For single X posts (`"format": "single"`) and LinkedIn posts (`"platform": "linkedin"`, `"format": "post"`), leave `"thread_posts": []`.

2. **`~/.worthshare/drafts/YYYY-MM-DD.md`**: A clean human-readable mirror of the same drafts.

### 5. Present & Suggest Next Step
Give a short summary of the drafts written (ID, platform, source facture, opening line) and suggest opening them in **`post-studio`** to review, edit inline, copy, or publish in a couple of clicks.
