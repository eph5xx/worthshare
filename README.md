# worthshare

**Turn your real Claude Code, Antigravity, and Codex sessions into X and LinkedIn posts worth reading.**

> [!NOTE]
> **Very early / experimental:** `worthshare` is at a very early stage and actively evolving. Skill prompts, scripts, and file formats under `~/.worthshare/` may change as things are tested in the wild.

AI content tools fail because they invent posts from zero. `worthshare` mines the real *facture* (bugs fought, benchmarks, pivots, workflows, shipped work) sitting inside your local coding-agent logs, pairs it with your voice and what's working on your feed today, and opens a clean local HTML studio to edit and post in a couple of clicks.

Read [POSITIONING.md](./POSITIONING.md) for the full thesis and design principles.

---

## The Skills

Each job is its own composable skill following the [Agent Skills](https://agentskills.io) spec, passing plain files through `~/.worthshare/`:

| Skill | What it does | Output |
| :--- | :--- | :--- |
| [`creator-context`](skills/creator-context/) | Initialize and maintain your persona, audience, voice, banned clichés, and soft privacy boundaries | `~/.worthshare/context.md` |
| [`session-mining`](skills/session-mining/) | Scan Claude Code, Antigravity, and Codex logs and extract concrete facture cards with verbatim receipts | `~/.worthshare/facture/YYYY-MM-DD.md` |
| [`social-trends`](skills/social-trends/) | Open your live X (or LinkedIn) feed in an agentic browser, scroll briefly, and note what's landing today and why | `~/.worthshare/trends/YYYY-MM-DD.md` |
| [`post-drafting`](skills/post-drafting/) | Draft X posts/threads and LinkedIn posts strictly grounded in mined facture + your voice | `~/.worthshare/drafts/YYYY-MM-DD.json` |
| [`post-studio`](skills/post-studio/) | Build and open a self-contained local HTML board to edit drafts, inspect receipts, copy, and post | `~/.worthshare/studio.html` |

```text
Claude Code / Antigravity / Codex logs
                │
                ▼
         session-mining ──┐
                          ├──► post-drafting ──► post-studio (HTML)
         social-trends ───┘          ▲
                                     │
                              creator-context
```

---

## Quick Start

### 1. Make the skills available to your agent

- **Antigravity**: Clone this repo (it includes `.agents/skills.json`), or add its `skills/` directory to `~/.gemini/config/skills.json`.
- **Claude Code / Codex / `agentskills.io` compatible agents**: Copy or symlink `skills/*` into `~/.claude/skills/` or `.agents/skills/`, or install with your skills CLI.

### 2. Run the pipeline step by step

1. **Initialize once:** Ask your agent to run **`creator-context`** to create `~/.worthshare/context.md` (it can auto-draft from your recent logs or past posts).
2. **Mine your week:** Ask your agent to run **`session-mining`** on the last 7 days of your coding sessions.
3. **Scout your feed *(optional)*:** Ask your agent to run **`social-trends`** to glance at your X feed and capture what's resonating right now.
4. **Draft posts:** Pick the stories you like and run **`post-drafting`**.
5. **Review & publish:** Run **`post-studio`** to open `~/.worthshare/studio.html`, tweak copy inline, copy or click straight into X / LinkedIn, and export your review metrics JSON.

---

## Requirements

- Python 3.9+ (standard library only — zero pip dependencies)
- Any agent supporting `SKILL.md` (Claude Code, Antigravity, Codex, etc.)
- Optional: an agentic browser (such as [Aside](https://aside.com), built-in browser, or Playwright) for `social-trends`

---

## License

[MIT](./LICENSE)
