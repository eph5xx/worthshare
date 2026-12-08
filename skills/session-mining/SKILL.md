---
name: session-mining
description: >-
  Use when the user wants to mine their Claude Code, Antigravity, or Codex
  session logs to find real, post-worthy stories and concrete facture
  (receipts, bugs fought, numbers, pivots, workflows, shipped work) and save
  them as facture cards (~/.worthshare/facture/YYYY-MM-DD.md).
---

# Session Mining

Extract real, lived **facture** (*receipts*: specific bugs, benchmarks, cost/speed numbers, clever agent tricks, pivots, and shipped artifacts) from local coding-agent logs so downstream posts are grounded in actual experience — never invented from scratch.

---

## Steps

### 1. Load Context (Optional)
Check `.worthshare/context.md` then `~/.worthshare/context.md`.
- If present, note the user's audience, topics, and soft privacy boundaries (public projects vs. internal names to generalize or skip).
- If missing, continue with reasonable defaults and mention at the end that `creator-context` can personalize future runs.

### 2. Index Recent Sessions
Run the bundled helper script (resolve path relative to this skill directory):

```bash
python3 scripts/scan_logs.py list --days 7 --limit 30
```

Adjust `--days`, `--agent` (`claude|antigravity|codex`), or `--project` if the user scoped the request.

From the JSON list, pick **4–8 promising sessions** to inspect:
- Favor multi-turn sessions with real depth, clear titles/prompts, or notable builds/debugging.
- Skip trivial 1-turn plumbing, pure git chores, or projects the user asked to skip.

### 3. Read Compact Digests
For each candidate session, run:

```bash
python3 scripts/scan_logs.py digest "<session_path>" --max-chars 12000
```

Never dump raw multi-megabyte `.jsonl` files directly into context — always use `scan_logs.py digest`.

### 4. Extract Facture Cards
Look for the **5% gold** that a real builder on X or LinkedIn would stop scrolling for:
- **Counter-intuitive bug or failure** ("I assumed X caused it; the real culprit was Y").
- **Concrete delta / numbers** (latency, cost, token count, lines deleted, time saved — *only exact numbers seen in the log*).
- **Workflow or agent trick** (a prompt pattern, tool setup, or verification loop that unexpectedly worked or failed).
- **Sharp pivot or trade-off** (choosing simpler architecture over a hype approach, and why).
- **Shipped artifact** (something real built from scratch in a session with an interesting twist).

**Strict Grounding & Privacy Rules:**
- **Zero invention:** Every number, error, tool, or quote must appear in the digested log. If a detail isn't in the log, don't guess it.
- **Reasonable privacy hygiene:** Never copy API keys, tokens, credentials, local paths, or private URLs. Generalize internal repo/client names (e.g., *"an internal analytics service"*) unless the user's context marks them public, and tag anything uncertain with `[CHECK PRIVACY]`.

### 5. Save Facture Cards
Write **3–7 distinct cards** to `~/.worthshare/facture/YYYY-MM-DD.md` (create the directory if needed) using this structure:

```markdown
# Mined Facture — YYYY-MM-DD

Window: last 7 days | Agents scanned: Claude Code, Antigravity, Codex

---

## F1: <Short, concrete story title>
- **Category:** bug | benchmark | workflow | trade-off | build
- **Source:** `<agent>` / `<project or generalized label>` (`<session_id_prefix>`)
- **Why it's worth sharing:** 1–2 sentences on the tension, surprise, or takeaway.
- **Receipts (verbatim from log):**
  - Exact fact, number, command, or quote #1
  - Exact fact, number, or turning point #2
- **Possible media/proof:** What screenshot, terminal snippet, or diff would make this post hit harder.
- **Privacy note:** Public-safe / Generalized `<name>` / `[CHECK PRIVACY]`
```

### 6. Present & Suggest Next Step
Show the user a crisp numbered list of the mined cards (ID + title + 1-line hook + any privacy flags) and stop here — do **not** jump straight into drafting automatically.

Suggest the natural next step:
- Pick the card IDs they like (and optionally add a 1-sentence personal take on any of them) and run **`post-drafting`** — or run **`social-trends`** first if they want to align formats with what's landing on X today.
