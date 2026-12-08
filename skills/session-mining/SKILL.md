---
name: session-mining
description: >-
  Use when the user wants to mine their Claude Code, Antigravity, or Codex
  session logs to find real, post-worthy stories and concrete facture
  (receipts, bugs fought, numbers, pivots, workflows, shipped work) and save
  them as facture cards (~/.worthshare/facture/YYYY-MM-DD.md).
---

# Session Mining

Extract real, lived **facture** (*receipts*: bugs you actually hit, builds you shipped, real numbers from tools/APIs, sharp pivots, and your own blunt reactions) from local coding-agent logs.

**Core rule:** Mine **what the user said and what actually happened** — never quote AI brainstorming or unverified guesses back to the user as "lived experience."

---

## Steps

### 1. Load Context (Optional)
Check `.worthshare/context.md` then `~/.worthshare/context.md`.
- Note the user's topics, public projects, privacy boundaries, and any optional **Mining Taste** preferences (types of stories they liked or rejected).
- If missing, continue with sensible defaults and mention at the end that `creator-context` can personalize future runs.

### 2. Scan the Full Window & Cluster Stories
Run the bundled helper script (resolve path relative to this skill directory):

```bash
python3 scripts/scan_logs.py list --days 7 --limit 25
```

Adjust `--days`, `--agent` (e.g. `claude,antigravity`), or `--project` if the user scoped the request.
- Check `meta.total_in_window`, `meta.date_range`, and `meta.projects` so you know what the full window holds. If `meta.truncated` is true, also glance at `--sort recent --limit 15` (or filter by an underrepresented project) so fresh non-dominant-project work isn't missed.
- **Cluster before inspecting:** Group related sessions across Claude Code, Antigravity, and git worktrees (already normalized in `project`) into **candidate stories** rather than treating fragments separately.
- **Triage by evidence, not recency:**
  - Favor `kind: "build"` and `kind: "investigation"` sessions with real user back-and-forth (`user_arc`), PRs, diffs, tool errors, or external data pulls.
  - **Skip `kind: "chat"` by default** unless `user_arc` clearly contains a sharp, user-authored observation.
  - Skip projects/topics barred by `context.md` privacy boundaries, and skip pure image-dump or routine chore sessions.

### 3. Read Evidence (User Trail + Hard Tool Receipts)
For the top **4–8 candidate stories**, run:

```bash
python3 scripts/scan_logs.py evidence "<session_path>" --max-chars 10000
```

This shows the **entire User Trail** (without slicing out the middle), ranked **Execution Receipts** (errors, PRs, commits, API/command outputs), and compact assistant outcomes.
- When a specific receipt, error, or quote looks promising, verify it verbatim with:

```bash
python3 scripts/scan_logs.py turn "<session_path>" <turn_idx_or_range>
```

Never dump raw multi-megabyte `.jsonl` files directly into context.

### 4. Apply the Taste Filter (Be Ruthless)

#### Evidence Hierarchy (Non-Negotiable)
1. **Primary (mine this):**
   - **User messages:** What the user noticed, questioned, pushed back on, broke, or reacted to in their own words.
   - **Hard execution results:** Tool outputs, errors, diffs, PRs, commits, shipped code, and **real tool-fetched external data** (analytics, SERP/keyword pulls, API benchmarks).
2. **Supporting only:** Assistant text *strictly* when it summarizes a verified tool result from Tier 1.
3. **Disqualified (never mine as facture):**
   - **AI-quoting-AI:** User asked an open question; AI wrote a clever framework, coined a catchy term, or gave architecture advice, and nothing was actually built, tested, or measured.
   - **Unverified AI guesses:** AI speculated or told the user *"run X to check"*, and X was never actually run.
   - **PR-changelog trivia:** *"160/160 tests passed, 3 CI checks green, bumped v3.0.3"* with no surprising bug, constraint, or trade-off.
   - **Inflated micro-nits:** A 1-URL quirk or single funny classifier score padded into a full essay card — either put it in **Quick X Hits** or drop it.

#### The 4-Question Gut Check (for every Strong Story)
Before keeping a Strong Story, verify all four:
1. **Did it actually happen?** Built, broke, measured, or fetched from real data — not just discussed.
2. **One-line tension:** Can you state it plainly as *"Expected X -> Actually Y"* or *"Tried X -> Hit weird problem Y"*? If not, cut it.
3. **Non-boring receipt:** Is there at least one surprising number, failure mode, real diff, or blunt user reaction (not test-pass boilerplate)?
4. **Outside interest:** Would another builder stop scrolling for it, or is it private housekeeping?

#### Grounding & Privacy Rules
- **Zero invention:** Every number, error, tool, PR, or quote must appear verbatim in `evidence` or `turn` output.
- **Real media only:** Under `Media/proof on disk`, list ONLY real PR URLs, commits, artifact/image file paths, or exact terminal outputs that actually exist in the log. If none exist, write `None (text-only)` — **never invent hypothetical screenshots**.
- **Privacy hygiene:** Never copy API keys, tokens, credentials, local paths, or private URLs. Generalize internal/unannounced project names per `context.md` and tag anything uncertain with `[CHECK PRIVACY]`.

### 5. Save Tiered Facture (Zero Minimum Quota)
Write to `~/.worthshare/facture/YYYY-MM-DD.md` (create the directory if needed).
- **No forced quota:** Aim for **0–4 Strong Stories** (`F1`..`F4`) and **0–3 Quick X Hits** (`Q1`..`Q3`). Two great stories beat seven padded ones. If nothing clears the bar, say so honestly.

```markdown
# Mined Facture — YYYY-MM-DD

Window: last 7 days (YYYY-MM-DD to YYYY-MM-DD) | Agents scanned: Claude Code, Antigravity | Sessions scanned: N

---

## Strong Stories

### F1: <Short, concrete story title>
- **Category:** bug | benchmark | workflow | trade-off | build
- **Source:** `<agent>` / `<project or generalized label>` (`<session_id_prefix>`, ...)
- **Tension:** 1 plain sentence (`Expected X -> Actually Y` or `Tried X -> Hit Y`).
- **User's own words:** 1–2 verbatim user quotes that capture the real reaction or pushback (omit if none stand out).
- **Verified receipts:**
  - `[tool]` / `[diff/pr]` / `[user]` Exact surprising fact, number, failure, or data point #1
  - `[tool]` / `[diff/pr]` / `[user]` Exact fact or turning point #2
- **Media/proof on disk:** Exact PR URL, commit hash, saved image/artifact path, or `None (text-only)`.
- **Privacy note:** Public-safe / Generalized `<name>` / `[CHECK PRIVACY]`

---

## Quick X Hits (1–2 line observations)

- **Q1** (`<project>`, `<id>`): <1–2 punchy sentences with the exact concrete detail or funny score.> *(Privacy: Public-safe / `[CHECK PRIVACY]`)*

---

## Skipped (Sanity Check)
- Brief 2–4 bullets naming notable clusters/sessions you skipped and why (e.g., brainstorm-only chats, privacy-scoped repos, routine chores) so the user can pull one back in 1 reply.
```

### 6. Present & Stop
Show the user a short, scannable list — **Strong Stories** (ID + title + 1-line tension + privacy flag), **Quick X Hits** (if any), and a 1-line note on what was skipped. Keep it tight; do **not** jump straight into drafting automatically.

Suggest the natural next step:
- Pick IDs (e.g., `F1, Q1`) — or tell you why a card feels weak / what you'd rather mine — and run **`post-drafting`** (or **`social-trends`** first).
- Mention that if they reject or love specific kinds of cards, they can ask to save that preference under `Mining Taste` in `~/.worthshare/context.md`.
