#!/usr/bin/env python3
"""Compile worthshare drafts JSON into a self-contained local HTML review studio.

Usage:
  python3 build_studio.py [--input PATH] [--output PATH] [--open]
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>worthshare studio</title>
<style>
  :root {
    --bg: #f6f4ef;
    --surface: #ffffff;
    --surface-muted: #f1efe9;
    --ink: #18181b;
    --ink-soft: #52525b;
    --ink-faint: #71717a;
    --border: #e4e1d8;
    --border-strong: #cfc9bc;
    --accent: #111827;
    --accent-hover: #27272a;
    --x-bg: #18181b;
    --x-fg: #ffffff;
    --li-bg: #0a66c2;
    --li-fg: #ffffff;
    --ok: #15803d;
    --ok-bg: #dcfce7;
    --warn: #b45309;
    --warn-bg: #fef3c7;
    --err: #b91c1c;
    --err-bg: #fee2e2;
    --radius: 12px;
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }

  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }

  .wrap {
    max-width: 920px;
    margin: 0 auto;
    padding: 32px 20px 80px;
  }

  header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    padding-bottom: 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
  }

  .brand h1 {
    margin: 0;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }

  .brand .meta {
    margin-top: 4px;
    font-size: 13px;
    color: var(--ink-faint);
    font-family: var(--font-mono);
  }

  .header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .toolbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 24px;
  }

  .pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .pill {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink-soft);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s, color 0.15s;
  }

  .pill:hover { border-color: var(--border-strong); color: var(--ink); }
  .pill.active {
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }

  .stats {
    font-size: 13px;
    color: var(--ink-faint);
    display: flex;
    gap: 14px;
  }

  .stats strong { color: var(--ink); font-weight: 600; }

  .cards {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px 22px;
    box-shadow: 0 1px 2px rgba(24, 24, 27, 0.03);
    transition: opacity 0.15s, border-color 0.15s;
  }

  .card.status-skipped { opacity: 0.58; }
  .card.status-posted { border-color: #bbf7d0; }

  .card-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 10px;
  }

  .card-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }

  .badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.01em;
  }

  .badge-x { background: var(--x-bg); color: var(--x-fg); }
  .badge-li { background: var(--li-bg); color: var(--li-fg); }
  .badge-id { background: var(--surface-muted); color: var(--ink-soft); font-family: var(--font-mono); }
  .badge-facture { background: var(--surface-muted); color: var(--ink); font-weight: 500; }
  .badge-warn { background: var(--warn-bg); color: var(--warn); }
  .badge-edited { background: #ede9fe; color: #5b21b6; }

  .status-select {
    font-family: var(--font-sans);
    font-size: 12px;
    font-weight: 500;
    padding: 4px 10px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    cursor: pointer;
  }

  .angle {
    margin: 0 0 12px;
    font-size: 13px;
    color: var(--ink-faint);
  }

  .editor-wrap {
    position: relative;
  }

  textarea.post-input {
    width: 100%;
    min-height: 120px;
    resize: vertical;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 15px;
    font-family: var(--font-sans);
    font-size: 15px;
    line-height: 1.55;
    color: var(--ink);
    background: #fcfbf9;
    transition: border-color 0.15s, background 0.15s;
  }

  textarea.post-input:focus {
    outline: none;
    border-color: var(--accent);
    background: #ffffff;
  }

  .thread-item {
    margin-bottom: 12px;
  }

  .thread-item-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 5px;
    font-size: 12px;
    color: var(--ink-faint);
    font-family: var(--font-mono);
  }

  .counter-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 6px;
    font-size: 12px;
    color: var(--ink-faint);
    font-family: var(--font-mono);
  }

  .count-ok { color: var(--ink-faint); }
  .count-warn { color: var(--warn); font-weight: 600; }
  .count-over { color: var(--err); font-weight: 700; }

  .revert-btn {
    background: none;
    border: none;
    color: var(--ink-faint);
    text-decoration: underline;
    cursor: pointer;
    font-size: 12px;
    padding: 0;
  }
  .revert-btn:hover { color: var(--ink); }

  details.receipts {
    margin-top: 14px;
    border: 1px solid var(--border);
    border-radius: 9px;
    background: var(--surface-muted);
    padding: 10px 14px;
    font-size: 13px;
  }

  details.receipts summary {
    cursor: pointer;
    font-weight: 600;
    color: var(--ink-soft);
    user-select: none;
  }

  details.receipts ul {
    margin: 10px 0 6px;
    padding-left: 18px;
    color: var(--ink);
  }

  details.receipts li { margin-bottom: 5px; }

  .media-idea {
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px dashed var(--border-strong);
    color: var(--ink-soft);
  }

  .card-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
  }

  .btn-group {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    text-decoration: none;
    transition: background 0.15s, border-color 0.15s, transform 0.05s;
  }

  .btn:hover { border-color: var(--border-strong); background: var(--surface-muted); }
  .btn:active { transform: translateY(1px); }

  .btn-primary {
    background: var(--accent);
    border-color: var(--accent);
    color: #fff;
  }
  .btn-primary:hover { background: var(--accent-hover); border-color: var(--accent-hover); }

  .btn-li {
    background: var(--li-bg);
    border-color: var(--li-bg);
    color: #fff;
  }
  .btn-li:hover { background: #004182; border-color: #004182; }

  .btn-sm {
    padding: 4px 9px;
    font-size: 12px;
  }

  .empty {
    text-align: center;
    padding: 56px 20px;
    color: var(--ink-faint);
    background: var(--surface);
    border: 1px dashed var(--border-strong);
    border-radius: var(--radius);
  }

  #toast {
    position: fixed;
    bottom: 24px;
    right: 24px;
    background: var(--accent);
    color: #fff;
    padding: 10px 16px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 500;
    opacity: 0;
    pointer-events: none;
    transform: translateY(8px);
    transition: opacity 0.2s, transform 0.2s;
    z-index: 999;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
  }

  #toast.show { opacity: 1; transform: translateY(0); }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <h1>worthshare studio</h1>
      <div class="meta" id="batch-meta"></div>
    </div>
    <div class="header-actions">
      <button class="btn" id="export-btn" title="Download original vs edited drafts and status for measuring skill quality">Export review log (JSON)</button>
    </div>
  </header>

  <div class="toolbar">
    <div class="pills" id="platform-filters">
      <button class="pill active" data-platform="all">All</button>
      <button class="pill" data-platform="x">X</button>
      <button class="pill" data-platform="linkedin">LinkedIn</button>
    </div>
    <div class="pills" id="status-filters">
      <button class="pill active" data-status="all">All statuses</button>
      <button class="pill" data-status="draft">Draft</button>
      <button class="pill" data-status="ready">Ready</button>
      <button class="pill" data-status="posted">Posted</button>
      <button class="pill" data-status="skipped">Skipped</button>
    </div>
    <div class="stats" id="stats-bar"></div>
  </div>

  <main class="cards" id="cards"></main>
</div>

<div id="toast"></div>

<script id="worthshare-data" type="application/json">__WORTHSHARE_JSON__</script>
<script>
(function () {
  const DATA = JSON.parse(document.getElementById("worthshare-data").textContent);
  const STORAGE_KEY = "worthshare_studio_" + (DATA.generated_at || "latest");

  let savedState = {};
  try {
    savedState = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (e) {
    savedState = {};
  }

  let activePlatform = "all";
  let activeStatus = "all";
  let toastTimer = null;

  function persist() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(savedState)); } catch (e) {}
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2400);
  }

  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      showToast(label || "Copied to clipboard");
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      showToast(label || "Copied to clipboard");
    }
  }

  function getOriginalPosts(d) {
    if (d.format === "thread" && Array.isArray(d.thread_posts) && d.thread_posts.length > 0) {
      return d.thread_posts.slice();
    }
    return [d.content || ""];
  }

  function getCurrentState(d) {
    const orig = getOriginalPosts(d);
    const st = savedState[d.id] || {};
    return {
      posts: Array.isArray(st.posts) && st.posts.length === orig.length ? st.posts : orig.slice(),
      status: st.status || d.status || "draft",
    };
  }

  function setDraftState(id, patch, d) {
    const cur = getCurrentState(d);
    savedState[id] = { ...cur, ...patch };
    persist();
  }

  function isEdited(d) {
    const orig = getOriginalPosts(d);
    const cur = getCurrentState(d).posts;
    return orig.some((t, i) => (cur[i] || "") !== t);
  }

  function wordDiffRatio(a, b) {
    if (a === b) return 0;
    const wa = (a || "").trim().split(/\s+/).filter(Boolean);
    const wb = (b || "").trim().split(/\s+/).filter(Boolean);
    if (!wa.length && !wb.length) return 0;
    const setA = new Set(wa);
    const setB = new Set(wb);
    let overlap = 0;
    for (const w of setA) if (setB.has(w)) overlap++;
    const union = new Set([...setA, ...setB]).size;
    return union ? Number((1 - overlap / union).toFixed(3)) : 0;
  }

  function autoResize(ta) {
    ta.style.height = "auto";
    ta.style.height = Math.max(104, ta.scrollHeight + 4) + "px";
  }

  function renderMeta() {
    const parts = [];
    if (DATA.generated_at) parts.push("generated " + DATA.generated_at);
    if (DATA.facture_file) parts.push("facture: " + DATA.facture_file);
    if (DATA.trends_file) parts.push("trends: " + DATA.trends_file);
    document.getElementById("batch-meta").textContent = parts.join(" · ");
  }

  function renderStats() {
    const drafts = DATA.drafts || [];
    let posted = 0, ready = 0, edited = 0;
    for (const d of drafts) {
      const st = getCurrentState(d);
      if (st.status === "posted") posted++;
      if (st.status === "ready") ready++;
      if (isEdited(d)) edited++;
    }
    document.getElementById("stats-bar").innerHTML =
      `<span><strong>${drafts.length}</strong> drafts</span>` +
      `<span><strong>${ready}</strong> ready</span>` +
      `<span><strong>${posted}</strong> posted</span>` +
      `<span><strong>${edited}</strong> edited</span>`;
  }

  function countClass(platform, len) {
    if (platform === "x") {
      if (len > 280) return "count-over";
      if (len > 250) return "count-warn";
      return "count-ok";
    }
    if (len > 3000) return "count-over";
    return "count-ok";
  }

  function countLabel(platform, len) {
    if (platform === "x") {
      return `${len} / 280 chars` + (len > 280 ? " (over X limit)" : "");
    }
    const fold = len > 210 ? " · past ~210-char fold" : " · fits above fold";
    return `${len} chars${fold}`;
  }

  function renderCards() {
    const container = document.getElementById("cards");
    container.innerHTML = "";
    const drafts = (DATA.drafts || []).filter((d) => {
      const st = getCurrentState(d);
      if (activePlatform !== "all" && d.platform !== activePlatform) return false;
      if (activeStatus !== "all" && st.status !== activeStatus) return false;
      return true;
    });

    if (!drafts.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "No drafts match the current filter.";
      container.appendChild(empty);
      renderStats();
      return;
    }

    for (const d of drafts) {
      const st = getCurrentState(d);
      const isThread = d.format === "thread" && st.posts.length > 1;
      const card = document.createElement("article");
      card.className = "card status-" + st.status;

      // Top bar
      const top = document.createElement("div");
      top.className = "card-top";

      const badges = document.createElement("div");
      badges.className = "card-badges";

      const idBadge = document.createElement("span");
      idBadge.className = "badge badge-id";
      idBadge.textContent = d.id || "D?";
      badges.appendChild(idBadge);

      const platBadge = document.createElement("span");
      platBadge.className = "badge " + (d.platform === "linkedin" ? "badge-li" : "badge-x");
      platBadge.textContent = d.platform === "linkedin" ? "LinkedIn" : (isThread ? `X Thread (${st.posts.length})` : "X");
      badges.appendChild(platBadge);

      if (d.facture_id || d.facture_title) {
        const fBadge = document.createElement("span");
        fBadge.className = "badge badge-facture";
        fBadge.textContent = [d.facture_id, d.facture_title].filter(Boolean).join(" · ");
        badges.appendChild(fBadge);
      }

      if (d.privacy_note && d.privacy_note.toLowerCase() !== "public-safe") {
        const pBadge = document.createElement("span");
        pBadge.className = "badge badge-warn";
        pBadge.textContent = d.privacy_note;
        badges.appendChild(pBadge);
      }

      const editedBadge = document.createElement("span");
      editedBadge.className = "badge badge-edited";
      editedBadge.textContent = "Edited";
      editedBadge.style.display = isEdited(d) ? "inline-flex" : "none";
      badges.appendChild(editedBadge);

      top.appendChild(badges);

      const sel = document.createElement("select");
      sel.className = "status-select";
      for (const optVal of ["draft", "ready", "posted", "skipped"]) {
        const opt = document.createElement("option");
        opt.value = optVal;
        opt.textContent = optVal.charAt(0).toUpperCase() + optVal.slice(1);
        if (st.status === optVal) opt.selected = true;
        sel.appendChild(opt);
      }
      sel.addEventListener("change", () => {
        setDraftState(d.id, { status: sel.value }, d);
        renderCards();
      });
      top.appendChild(sel);
      card.appendChild(top);

      if (d.angle) {
        const angleEl = document.createElement("p");
        angleEl.className = "angle";
        angleEl.textContent = d.angle;
        card.appendChild(angleEl);
      }

      // Editor area
      const editorWrap = document.createElement("div");
      editorWrap.className = "editor-wrap";

      const revertBtn = document.createElement("button");
      revertBtn.className = "revert-btn";
      revertBtn.textContent = "Revert to original";
      revertBtn.style.display = isEdited(d) ? "inline" : "none";
      revertBtn.addEventListener("click", () => {
        setDraftState(d.id, { posts: getOriginalPosts(d) }, d);
        renderCards();
        showToast("Reverted " + d.id);
      });

      if (isThread) {
        st.posts.forEach((postText, idx) => {
          const item = document.createElement("div");
          item.className = "thread-item";

          const head = document.createElement("div");
          head.className = "thread-item-head";
          const labelSpan = document.createElement("span");
          labelSpan.textContent = `Post ${idx + 1} / ${st.posts.length}`;
          const miniCopy = document.createElement("button");
          miniCopy.className = "btn btn-sm";
          miniCopy.textContent = "Copy";
          miniCopy.addEventListener("click", () => {
            const latest = getCurrentState(d).posts[idx] || "";
            copyText(latest, `Copied ${d.id} (${idx + 1}/${st.posts.length})`);
          });
          head.appendChild(labelSpan);
          head.appendChild(miniCopy);
          item.appendChild(head);

          const ta = document.createElement("textarea");
          ta.className = "post-input";
          ta.value = postText;
          item.appendChild(ta);

          const cRow = document.createElement("div");
          cRow.className = "counter-row";
          const cSpan = document.createElement("span");
          cSpan.className = countClass("x", postText.length);
          cSpan.textContent = countLabel("x", postText.length);
          cRow.appendChild(cSpan);
          if (idx === st.posts.length - 1) cRow.appendChild(revertBtn);
          item.appendChild(cRow);

          ta.addEventListener("input", () => {
            autoResize(ta);
            const cur = getCurrentState(d).posts.slice();
            cur[idx] = ta.value;
            setDraftState(d.id, { posts: cur }, d);
            cSpan.className = countClass("x", ta.value.length);
            cSpan.textContent = countLabel("x", ta.value.length);
            const ed = isEdited(d);
            editedBadge.style.display = ed ? "inline-flex" : "none";
            revertBtn.style.display = ed ? "inline" : "none";
            renderStats();
          });

          editorWrap.appendChild(item);
          requestAnimationFrame(() => autoResize(ta));
        });
      } else {
        const ta = document.createElement("textarea");
        ta.className = "post-input";
        ta.value = st.posts[0] || "";
        editorWrap.appendChild(ta);

        const cRow = document.createElement("div");
        cRow.className = "counter-row";
        const cSpan = document.createElement("span");
        cSpan.className = countClass(d.platform, ta.value.length);
        cSpan.textContent = countLabel(d.platform, ta.value.length);
        cRow.appendChild(cSpan);
        cRow.appendChild(revertBtn);
        editorWrap.appendChild(cRow);

        ta.addEventListener("input", () => {
          autoResize(ta);
          setDraftState(d.id, { posts: [ta.value] }, d);
          cSpan.className = countClass(d.platform, ta.value.length);
          cSpan.textContent = countLabel(d.platform, ta.value.length);
          const ed = isEdited(d);
          editedBadge.style.display = ed ? "inline-flex" : "none";
          revertBtn.style.display = ed ? "inline" : "none";
          renderStats();
        });

        requestAnimationFrame(() => autoResize(ta));
      }

      card.appendChild(editorWrap);

      // Source facture receipts drawer
      const receipts = Array.isArray(d.receipts) ? d.receipts : [];
      if (receipts.length || d.media_idea) {
        const det = document.createElement("details");
        det.className = "receipts";
        const sum = document.createElement("summary");
        sum.textContent = `Source facture & receipts (${receipts.length})`;
        det.appendChild(sum);
        if (receipts.length) {
          const ul = document.createElement("ul");
          for (const r of receipts) {
            const li = document.createElement("li");
            li.textContent = r;
            ul.appendChild(li);
          }
          det.appendChild(ul);
        }
        if (d.media_idea) {
          const mi = document.createElement("div");
          mi.className = "media-idea";
          mi.innerHTML = "<strong>Media idea:</strong> ";
          mi.appendChild(document.createTextNode(d.media_idea));
          det.appendChild(mi);
        }
        card.appendChild(det);
      }

      // Action bar
      const actions = document.createElement("div");
      actions.className = "card-actions";

      const leftBtns = document.createElement("div");
      leftBtns.className = "btn-group";

      const copyBtn = document.createElement("button");
      copyBtn.className = "btn";
      copyBtn.textContent = isThread ? "Copy full thread" : "Copy text";
      copyBtn.addEventListener("click", () => {
        const posts = getCurrentState(d).posts;
        const joined = isThread ? posts.join("\n\n---\n\n") : (posts[0] || "");
        copyText(joined, "Copied " + d.id);
      });
      leftBtns.appendChild(copyBtn);

      if (d.platform === "x") {
        const xBtn = document.createElement("button");
        xBtn.className = "btn btn-primary";
        xBtn.textContent = isThread ? "Open Post 1 in X" : "Post on X";
        xBtn.addEventListener("click", () => {
          const first = getCurrentState(d).posts[0] || "";
          const url = "https://x.com/intent/tweet?text=" + encodeURIComponent(first);
          window.open(url, "_blank", "noopener,noreferrer");
        });
        leftBtns.appendChild(xBtn);
      } else {
        const liBtn = document.createElement("button");
        liBtn.className = "btn btn-li";
        liBtn.textContent = "Post on LinkedIn";
        liBtn.addEventListener("click", () => {
          const body = getCurrentState(d).posts[0] || "";
          copyText(body, "Copied & opening LinkedIn (paste if prefill trims)");
          const url = "https://www.linkedin.com/feed/?shareActive=true&text=" + encodeURIComponent(body);
          window.open(url, "_blank", "noopener,noreferrer");
        });
        leftBtns.appendChild(liBtn);
      }

      actions.appendChild(leftBtns);

      const rightBtns = document.createElement("div");
      rightBtns.className = "btn-group";
      const postedBtn = document.createElement("button");
      postedBtn.className = "btn";
      postedBtn.textContent = st.status === "posted" ? "Posted ✓" : "Mark posted";
      postedBtn.addEventListener("click", () => {
        const next = st.status === "posted" ? "draft" : "posted";
        setDraftState(d.id, { status: next }, d);
        renderCards();
        showToast(next === "posted" ? d.id + " marked posted" : d.id + " moved back to draft");
      });
      rightBtns.appendChild(postedBtn);
      actions.appendChild(rightBtns);

      card.appendChild(actions);
      container.appendChild(card);
    }

    renderStats();
  }

  document.getElementById("platform-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-platform]");
    if (!btn) return;
    activePlatform = btn.dataset.platform;
    document.querySelectorAll("#platform-filters .pill").forEach((p) => p.classList.toggle("active", p === btn));
    renderCards();
  });

  document.getElementById("status-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-status]");
    if (!btn) return;
    activeStatus = btn.dataset.status;
    document.querySelectorAll("#status-filters .pill").forEach((p) => p.classList.toggle("active", p === btn));
    renderCards();
  });

  document.getElementById("export-btn").addEventListener("click", () => {
    const drafts = DATA.drafts || [];
    const items = drafts.map((d) => {
      const orig = getOriginalPosts(d).join("\n\n---\n\n");
      const curState = getCurrentState(d);
      const finalText = curState.posts.join("\n\n---\n\n");
      return {
        id: d.id,
        facture_id: d.facture_id,
        platform: d.platform,
        format: d.format,
        status: curState.status,
        was_edited: orig !== finalText,
        edit_ratio: wordDiffRatio(orig, finalText),
        original_text: orig,
        final_text: finalText,
      };
    });
    const summary = {
      exported_at: new Date().toISOString(),
      batch_generated_at: DATA.generated_at || null,
      facture_file: DATA.facture_file || null,
      counts: {
        total: items.length,
        posted: items.filter((x) => x.status === "posted").length,
        ready: items.filter((x) => x.status === "ready").length,
        skipped: items.filter((x) => x.status === "skipped").length,
        edited: items.filter((x) => x.was_edited).length,
      },
      items,
    };
    const blob = new Blob([JSON.stringify(summary, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "worthshare-review-" + new Date().toISOString().slice(0, 10) + ".json";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast("Exported review log JSON");
  });

  renderMeta();
  renderCards();
})();
</script>
</body>
</html>
"""


def find_latest_drafts(base_dir: Path) -> Path | None:
    drafts_dir = base_dir / "drafts"
    if not drafts_dir.exists():
        return None
    files = sorted(drafts_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def resolve_base_dir() -> Path:
    local_dir = Path.cwd() / ".worthshare"
    if (local_dir / "drafts").exists():
        return local_dir
    return Path.home() / ".worthshare"


def build_html(data: dict[str, Any]) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return HTML_TEMPLATE.replace("__WORTHSHARE_JSON__", payload)


def open_in_browser(html_path: Path) -> None:
    system = platform.system()
    try:
        if system == "Darwin":
            subprocess.Popen(["open", str(html_path)])
        elif system == "Linux":
            subprocess.Popen(["xdg-open", str(html_path)])
        elif system == "Windows":
            os.startfile(str(html_path))  # type: ignore[attr-defined]
    except Exception as exc:
        print(f"Note: could not auto-open browser ({exc}). Open manually: {html_path}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build self-contained HTML review studio for worthshare drafts.")
    parser.add_argument("--input", "-i", help="Path to drafts JSON file (default: latest in ~/.worthshare/drafts/).")
    parser.add_argument("--output", "-o", help="Path to output HTML file (default: ~/.worthshare/studio.html).")
    parser.add_argument("--open", action="store_true", help="Open the generated HTML file in the default browser.")
    args = parser.parse_args()

    base_dir = resolve_base_dir()
    if args.input:
        in_path = Path(os.path.expanduser(args.input))
    else:
        found = find_latest_drafts(base_dir)
        if not found:
            print(f"Error: no drafts JSON found in {base_dir / 'drafts'}. Pass --input <path>.", file=sys.stderr)
            return 1
        in_path = found

    if not in_path.exists():
        print(f"Error: input file not found: {in_path}", file=sys.stderr)
        return 1

    try:
        data = json.loads(in_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON in {in_path}: {exc}", file=sys.stderr)
        return 1

    out_path = Path(os.path.expanduser(args.output)) if args.output else (base_dir / "studio.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_html(data), encoding="utf-8")

    print(f"Studio built: {out_path} ({len(data.get('drafts', []))} drafts from {in_path.name})")
    if args.open:
        open_in_browser(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
