---
name: post-drafting
description: >-
  Use when the user wants to draft X (single posts or short threads) and
  LinkedIn posts grounded in mined facture cards (~/.worthshare/facture/),
  their creator context (~/.worthshare/context.md), and optionally today's
  social-trends snapshot. Saves validated drafts to ~/.worthshare/drafts/YYYY-MM-DD.json
  and renders the Markdown mirror.
---

# Post Drafting

Turn mined **facture** into sharp, human X and LinkedIn posts built around a real **idea** and a clear **target metric** — grounded strictly in verified receipts, never diary summaries or AI slop.

> **Core rule:** A facture card is *what happened*. A post is an **idea** — a transferable claim, irony, pattern, or lesson a stranger cares about. Facts from the session are only the **proof** that earns the reader's trust.

---

## Steps

### 1. Gather Inputs (With Strict Isolation)
Read:
1. **Creator context:** `.worthshare/context.md` or `~/.worthshare/context.md` — voice, audience, solo vs. team pronouns (`I` vs. `we`), banned phrases/formatting, privacy boundaries, and any `## Drafting Taste` notes.
2. **Mined facture:** The file the user named, or the latest file in `~/.worthshare/facture/`.
   - Read **both** `## Strong Stories` (`F1..Fn`) **and** `## Quick X Hits` (`Q1..Qn`). Quick X Hits are often the strongest native X material.
   - If the user named specific IDs (e.g., `F1, Q3`) or gave a personal take, prioritize those.
3. **Trends snapshot (optional):** Check `~/.worthshare/trends/` for a snapshot from the last 3 days.
   - **Isolation rule:** Use `trends/*.md` **only** for hook shapes, topic timing, and feed fatigue awareness. **Never** copy facts, metrics, handles, or facture IDs from a trends file — it may reference an earlier mining run.

**Execution mode:** Run **one-shot by default** (Steps 2–5 straight to validated JSON + Markdown). Only pause after Step 2 to pitch ideas for approval if the user explicitly asks to *"pitch ideas first"*.

---

### 2. Extract the Idea & Target Metric (Before Writing Copy)
Do NOT jump straight from facture card to post copy — that produces changelog summaries. For every candidate (`F1..Fn` and `Q1..Qn`), commit to:

1. **The Idea (Stranger Test):** Write one sentence stating the universal pattern, irony, counterintuitive claim, or rule that a reader who has *never heard of the user's product* still cares about.
   - *Summary (BAD):* "I ripped RAG chunking out of Biviu's SQLite lake and filled 30 cells for $0.0173."
   - *Idea (GOOD):* "Coding agents still reach for RAG chunking by default like it's 2024, even when whole-page reads cost $0.0006/cell — and most 'LLM extraction bugs' are silent HTML parser drops."
   - **One idea per post (split when needed):** If one facture card holds 2 unrelated lessons (e.g., RAG economics *and* a silent HTML parser drop), pick **one** sharp idea per post instead of gluing both into one cramped draft. Combining multiple receipts from one card is fine only when they all prove a single umbrella claim.
   - **Skip non-ideas:** If a whole `F*`/`Q*` card is just *"I built/fixed X today"* with no real angle, skip it and record it in `skipped_candidates` (no need to log pruned sub-angles from cards you did draft). Never pad a batch (zero minimum).
2. **Target Metric (Pick ONE per draft):**
   - `reply_debate` — Sharp, defensible claim or counterintuitive observation that makes peers immediately agree, disagree, or quote-tweet with their own take.
   - `war_story_replies` — Relatable builder mistake or pain paired with an exact receipt that makes peers reply *"same thing happened to me..."*.
   - `bookmark_save` — Concrete benchmark, unit economics, or reusable rule people save to reference later.
   - `laugh_share` — Dry, absurd 1–3 line contrast or self-own (especially native to `Quick X Hits`).
   - `product_curiosity` — Surprising real-world artifact or outcome that makes readers naturally check out the product without a sales pitch.
3. **Platform-First Routing (Drop 1:1 Mirroring):**
   - Route each idea **only** to the platform and format where its target metric wins (**0–7 drafts total**).
   - Do **not** default to "1 X + 1 LinkedIn per story."
   - `laugh_share` and crisp observations (`Q1..Qn`) -> **X `single`** only.
   - Deep technical breakdowns / postmortems -> **LinkedIn `post`**. Only add an X version of the same story if it has a genuinely distinct X-native hook/metric (never a shrunken summary of the LinkedIn post).
   - Two drafts for the same story on the same platform are allowed only if they optimize for *different* target metrics.
4. **Receipt Budget (Keep 1–3, Cut the Rest):**
   - Pick only the **1–3 receipts** that directly prove the idea.
   - Aggressively cut secondary domain tallies, internal table counts, and spec-sheet trivia that dilute the hook into an incident ticket.

---

### 3. Draft With Platform Mechanics & Real Voice

#### X (`single`)
- **One idea, zero setup:** Open directly with the sharp claim, ironic contrast, or absurd receipt. Never start with internal repo backstory.
- **Let it breathe:** Aim for **100–220 characters** (hard limit 280; >250 usually means you kept too many receipts).
- **Real voice, not "lowercased changelog":** Match `context.md` — dry understatement, crisp rhythm, real point of view. Reuse sharp lines from `User's own words` when they sound more human than a rewrite.

#### X (`thread`)
- **Rare:** Use only when a story has 2–3 genuinely standalone beats (2–3 posts preferred, max 4).
- **Lead with the sharpest/funniest hook in Post 1** — never bury the best receipt at the bottom of Post 3.
- Every post must be ≤ 280 chars (ideally ≤ 240). Set `"content"` to `"\n\n---\n\n".join(thread_posts)`.

#### LinkedIn (`post`)
- **Win the "See more" fold (first 2 lines ≤ ~200 chars):** Open with tension, a counterintuitive claim, or a crisp contrast — never *"We had X in our prototype..."*.
- **Outsider legibility:** Assume the reader does not know internal project names or architecture. Gloss proper nouns in 2–4 plain words on first mention (e.g., *"a fast zero-shot classifier"* instead of bare *"Jev"*; *"a 30-cell pricing table"* instead of *"27 SQLite lake docs / 19 scored cells"*).
- **Strict chronology:** If using a timeline, keep timestamps strictly chronological and non-overlapping.
- **Rhythm & close:** Short 1–2 sentence paragraphs, target **~650–1,300 chars**. End cleanly on a transferable takeaway or a genuine low-pressure peer question (only when natural — never engagement bait).
- **Outbound links:** Keep promotional URLs out of the main post (note *"Link in the comments."* if relevant). Only include a factual domain when it is genuinely part of the receipt.

#### Cross-Platform Grounding, Voice & Privacy Rules
- **Receipts are law:** Every surviving number, quote, tool, or outcome must trace strictly to the facture file or explicit user input. Never invent metrics, time spent, or backstories.
- **Solo vs. team pronouns:** Honor `context.md` strictly. If the user is a solo builder, use `"I"` / `"my"` consistently (never drift into `"we"` / `"our"` outside direct quotes).
- **Kill AI/LinkedIn slop:** Follow `context.md` bans (no em-dash spam, no emojis, no hashtag blocks, no *"Game changer"*, *"Let that sink in"*, *"I spent X hours so you don't have to"*, *"Excited to share"*).
- **Real media only:** `media_idea` must point to actual proof on disk (`Media/proof on disk`) or a 10-second screenshot from the session/public PR — never assign graphic-design homework (*"create a clean timeline diagram"*). Set `""` when text stands stronger alone.
- **Privacy contract (for `post-studio`):**
  - Use exact `"Public-safe"` when the draft itself is completely clean — including when the source facture card had `[CHECK PRIVACY]` solely for an item you omitted (like private repo PR URLs or user IDs).
  - Use `"[CHECK PRIVACY] <specific item to verify>"` whenever the drafted copy itself still needs human sign-off before posting (triggers `post-studio`'s warning badge).
  - Never leak local paths (`/Users/...`, `~/.worthshare/...`) into `content`, `thread_posts`, or `media_idea`.

---

### 4. Run the 5-Point Critic Gate
Before writing the final files, test every draft ruthlessly. Rewrite or drop any draft that fails:
1. **Idea vs. Diary:** Does line 1 grab a stranger who has never heard of this repo?
2. **Metric Reality:** What exact reply, quote-tweet, bookmark, or laugh does this earn? If the honest reaction is *"cool, good for you"* -> rewrite around a sharper idea or drop it.
3. **Receipt Bloat:** Can I cut 30% of the numbers/specs and make the idea hit harder?
4. **Voice & Outsider Check:** Consistent `"I"` vs. `"we"`, zero unexplained internal jargon, zero AI clichés.
5. **Receipt Truth:** Every surviving fact traces to the facture file (zero hallucinations, zero trends bleed).

---

### 5. Save, Validate, & Render Markdown Mirror
Create `~/.worthshare/drafts/` if needed and write **`~/.worthshare/drafts/YYYY-MM-DD.json`** matching this exact schema (backward-compatible with `post-studio`):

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
      "facture_id": "Q1",
      "facture_title": "Short title from facture card",
      "idea": "1-sentence transferable idea/irony a stranger cares about",
      "target_metric": "laugh_share",
      "angle": "1-line framing shown in post-studio",
      "receipts": [
        "Exact receipt 1 kept from facture",
        "Exact receipt 2 kept from facture"
      ],
      "content": "Exact draft text for X single or LinkedIn post.",
      "thread_posts": [],
      "media_idea": "",
      "privacy_note": "Public-safe",
      "status": "draft"
    }
  ],
  "skipped_candidates": [
    {
      "facture_id": "Q2",
      "reason": "1-line reason why this candidate was skipped"
    }
  ]
}
```

- Set `"trends_file": null` if no recent trends snapshot was used.
- For X threads (`"format": "thread"`), populate `"thread_posts"` with 2–4 strings (each ≤ 280 chars) and set `"content"` to `"\n\n---\n\n".join(thread_posts)`.
- For X singles and LinkedIn posts, leave `"thread_posts": []`.

Then run the bundled validator and Markdown mirror renderer (resolve `scripts/validate_drafts.py` relative to this skill directory):

```bash
python3 scripts/validate_drafts.py ~/.worthshare/drafts/YYYY-MM-DD.json \
  --context ~/.worthshare/context.md \
  --render-md ~/.worthshare/drafts/YYYY-MM-DD.md
```

Fix every `ERROR` and review every `WARN` (cramped X length, LinkedIn fold overflow, solo-builder `we` drift, privacy badge format, summary-mode `idea` overlap, design-homework `media_idea`), re-running until clean.

---

### 6. Present & Suggest Next Step
Give a tight summary of the batch:
- Each draft's **ID**, **platform/format**, **source**, **target metric**, **1-line idea**, and **opening line**.
- Any **skipped candidates** (1 line each).
- Suggest opening **`post-studio`** to review, edit inline, copy, or publish.
