---
name: creator-context
description: >-
  Use when the user wants to initialize, review, or update their personal
  worthshare creator context (~/.worthshare/context.md): who they are, who
  reads their X and LinkedIn posts, their voice, banned AI clichés, languages,
  and soft privacy boundaries. Run before other worthshare skills on a fresh
  setup, or whenever voice, focus, or projects change.
---

# Creator Context

You help the user create and maintain a shared personal context document that every other `worthshare` skill reads so they never have to repeat their voice, audience, or boundaries.

**Canonical path:** `~/.worthshare/context.md`
*(If a project-local `.worthshare/context.md` exists in the current repository, ask whether the user wants to update the project-specific override or the global `~/.worthshare/context.md`.)*

---

## Workflow

### Step 1: Check for Existing Context

Check `.worthshare/context.md` and `~/.worthshare/context.md`.

**If it exists:**
- Read it and briefly summarize what is captured — include its **Document version** and the last 2–3 **Changelog** entries.
- Ask which section(s) they want to update (e.g., new project, tighter voice rules, updated privacy list).
- Update only those sections, bump the version, and append a dated changelog entry.

**If it does not exist, offer two fast paths:**
1. **Auto-draft V1 (recommended):** Pull signals from what the user already has — a few past X/LinkedIn posts they paste (or links/files), plus an optional quick glance at their recent coding-agent sessions (using `skills/session-mining/scripts/scan_logs.py list --days 14` if available) — and draft a lean V1 for them to correct.
2. **Quick interview:** Walk through the sections below conversationally, 1–2 sections at a time. Never dump all questions in one wall of text.

After showing an auto-drafted V1, ask: *"What feels off, missing, or too private here?"*

---

## Sections to Capture

Keep the file crisp and high-signal (~60–120 lines total). Every line should actually change how downstream skills mine or write.

### 1. Who You Are & What You Build
- One-line bio (what you do right now, no corporate fluff).
- Active public themes or projects you're happy talking about.
- Your angle / point of view (what you care about or push back on).

### 2. Audience & Goal
- Who you want reading your posts (e.g., AI engineers, indie founders, technical leaders, potential customers).
- Primary platforms: **X**, **LinkedIn**, or both — and how your intent differs on each (if at all).
- What makes a post a win for you (conversations, inbound clients, hiring, documenting the build, sharpening ideas).

### 3. Languages & Formats
- Primary language(s) (e.g., English, Russian, or X in English / LinkedIn in English).
- Formats you naturally like (e.g., short observations, 1-chart/1-screenshot breakdowns, before/after engineering notes, mini-threads).

### 4. Voice & Anti-Slop Rules
Build this from **real writing** whenever possible (past posts, messages, or how the user actually talks in agent logs) rather than generic adjectives.
- **3–5 concrete voice traits**, each paired with a real example line or "sounds like / never sounds like" contrast.
- **Banned phrases & patterns** (e.g., *"I spent X hours so you don't have to"*, *"Game changer"*, *"Here's what I learned 🧵👇"*, excessive emojis, fake humility).
- **Formatting taste** (sentence length, lowercase vs standard casing, bullet tolerance, code/number density).

### 5. Soft Privacy Boundaries
Keep this reasonable, not bureaucratic:
- Default baseline: never include API keys, credentials, private URLs, local filesystem paths, or unreleased secrets.
- **Public by name:** Projects/products okay to mention directly.
- **Generalize or skip:** Internal project names, client names, or private repos that should be anonymized (e.g., *"a client's data pipeline"*) or skipped during mining.

### 6. Document Version & Changelog
Track changes at the bottom of the file:
```markdown
## Changelog
- **v1.0** (YYYY-MM-DD): Initial creator context.
```

---

## Save & Handoff

1. Write the finalized file to `~/.worthshare/context.md` (create `~/.worthshare/` if needed).
2. Confirm what was saved in 2–3 lines.
3. **Suggest next step (don't auto-run):** Mention that they can now run **`session-mining`** to pull real stories from their recent Claude Code / Antigravity / Codex logs.
