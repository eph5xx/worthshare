# worthshare — Positioning

**One-liner:** An agent skills kit that turns your real Claude Code, Antigravity, and Codex logs into X and LinkedIn posts worth reading.

---

## The Problem

Almost every AI content tool tries to invent posts from zero.

Give a generic prompt, get a generic post: recycled takes, fake drama, and zero proof that you actually built anything. Even when the grammar is polished, two things are broken:

1. **It isn't original** — the model is averaging the internet.
2. **It isn't about you** — the lived facts (*facture*) and experience didn't come from your work.

Meanwhile, builders who live in coding agents produce extraordinary raw material every single day: strange bugs untangled, real latency or cost numbers, dead ends that forced a better architecture, clever agent workflows, and shipped work. Almost all of it dies unread inside local JSONL session logs.

---

## The Idea

Don't ask AI to invent experiences. Point it at the ones you already had.

`worthshare` is a small, modular kit of agent skills (built on the [Agent Skills](https://agentskills.io) spec) for anyone who builds with **Claude Code**, **Antigravity**, or **Codex**:

1. **Know who you are** — capture your voice, audience, themes, and basic privacy boundaries once.
2. **Mine your real work** — scan recent coding-agent logs for genuine *facture*: concrete stories backed by verbatim receipts, numbers, and decisions.
3. **Read the room** — optionally scroll your live X (or LinkedIn) feed in an agentic browser to see what formats and angles are actually landing *today* and why.
4. **Draft without slop** — write X and LinkedIn posts strictly grounded in your mined receipts, in your voice.
5. **Edit & ship in two clicks** — open a clean local HTML studio to verify receipts, tweak copy, copy to clipboard, or jump straight into X / LinkedIn compose.

---

## Who It's For

- Founders, indie hackers, and engineers who already spend hours every week in Claude Code, Antigravity, or Codex.
- People who want to share real building-in-public work on X and LinkedIn, hate AI slop, and never remember what was interesting about their week when staring at a blank compose box.

**Who it is NOT for:**
- Automated ghostwriting farms or scheduled bot-posting accounts.
- People looking for a tool that manufactures viral threads out of thin air without real work behind them.

---

## Why Separate Skills?

`worthshare` intentionally splits the workflow into **five single-job skills** that pass plain files through `~/.worthshare/`:

| Skill | Job | Primary Metric |
| :--- | :--- | :--- |
| **`creator-context`** | Initialize & evolve your voice, audience, topics, and soft privacy rules | How rarely you have to correct voice downstream |
| **`session-mining`** | Extract real stories & verbatim receipts from Claude Code, Antigravity, and Codex logs | **Pick rate**: % of mined stories you actually want to post |
| **`social-trends`** | Scroll your live feed in an agentic browser to notice what's working *now* and why | How often scouted angles/formats sharpen drafts |
| **`post-drafting`** | Turn selected facture into X & LinkedIn drafts strictly grounded in receipts | **Edit distance**: how little you rewrite before posting |
| **`post-studio`** | Render a local HTML review board to edit, copy, open compose, and export feedback | Clicks to publish & review log (`kept` / `edited` / `skipped`) |

Splitting by job means:
- **You can diagnose failures cleanly.** If a draft is bad, you immediately know whether the *material* was weak (`session-mining`) or the *writing* was off (`post-drafting`).
- **You stay in control.** Mining does not blindly spam drafts; each skill finishes its job and suggests the logical next step.
- **You can swap or skip steps.** Already know what you want to write about? Skip mining. Don't care about today's feed? Skip `social-trends`.

---

## Core Principles

1. **Receipts over vibes.** Every claim, number, or lesson in a draft must trace back to real session facture — zero hallucinated benchmarks or fake anecdotes.
2. **Reasonable privacy, zero bureaucracy.** Don't require 20 config files on day one, but behave sensibly by default: scrub obvious secrets/keys/local paths and generalize internal project or client names unless the user says they're public.
3. **Thin, readable skills.** Short instructions beat giant rulebooks. Let the agent think, and push heavy mechanical work (parsing multi-MB JSONL logs, building interactive HTML) into tiny zero-dependency helper scripts.
4. **Human in the last mile.** `worthshare` brings you to a clean, editable HTML studio with 1-click compose intents — *you* decide what goes out under your name.
