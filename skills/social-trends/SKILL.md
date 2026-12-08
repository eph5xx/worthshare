---
name: social-trends
description: >-
  Use when the user wants to scout what is popular right now on X (or LinkedIn)
  and why, using an agentic browser to scroll their live feed and save a short
  trend and format snapshot (~/.worthshare/trends/YYYY-MM-DD.md) for drafting.
---

# Social Trends

Read the room before writing. Launch an agentic browser, briefly scroll the user's real feed, and notice **what is actually getting attention right now and why** — without turning into a viral-template factory.

---

## Steps

1. **Load context (if present):** Read `.worthshare/context.md` or `~/.worthshare/context.md` to know the user's niche, platforms, and taste.
2. **Pick the best available browser tool:**
   - Prefer the user's signed-in agentic browser (e.g., Aside if installed; follow its skill/CLI instructions).
   - Otherwise use whatever browser tool is available in this environment (built-in browser, Chrome MCP, Playwright).
   - If you hit a login wall, CAPTCHA, or anti-bot gate, **stop and tell the user** — never try to bypass it.
3. **Scroll & observe (~20–30 posts):**
   - Open X (`https://x.com/home`, or a specific list/search if the user asked for one). Optionally glance at LinkedIn (`https://www.linkedin.com/feed/`) if the user wants LinkedIn trends too.
   - Scroll a few screens and read what's genuinely getting strong replies, bookmarks, or quotes — not just engagement bait.
   - Pay attention to *why* a post worked: the hook, the concrete proof/artifact attached (screenshot, terminal snippet, benchmark, short clip), the tension or contrarian framing, and the rhythm.
4. **Save a short snapshot** to `~/.worthshare/trends/YYYY-MM-DD.md` (create the folder if needed):
   - **What's hot today (3–5 bullets):** Live topics, launches, or debates people in this feed actually care about right now.
   - **Formats & hooks landing right now (3–5 bullets):** Concrete structural patterns observed (with brief notes on *why* they work and what kind of artifact makes them land).
   - **Watch out / fatigue (1–2 bullets):** Overused angles or formats that already feel tired in the feed.
   - **Angles worth pairing with real work (2–3 bullets):** Light ideas for how a builder's real session story could connect naturally to today's conversation.
5. **Summarize & suggest next step:** Share the top 3 takeaways concisely and suggest running **`post-drafting`** (or **`session-mining`** first if no recent facture exists yet).
