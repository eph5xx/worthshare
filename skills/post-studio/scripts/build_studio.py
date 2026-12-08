#!/usr/bin/env python3
"""Compile worthshare drafts JSON into a self-contained local HTML post wall.

Usage:
  python3 build_studio.py [--input PATH] [--output PATH] [--open]
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import mimetypes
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
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="theme-color" content="#f4efe5" />
<title>Worthshare Studio</title>
<meta name="description" content="Review, edit, attach visuals, and publish X and LinkedIn drafts on one wall." />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..600&family=Figtree:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet" />
<style>
  :root {
    /* Dealt limewash-ochre palette (warm beige ground, crisp paper cards, espresso ink, zero violet) */
    --bg: #f4efe5;
    --surface: #e7dfcf;
    --surface-hover: #ded4c0;
    --card: #fcfbf8;
    --ink: #29251e;
    --ink-2: #4b443a;
    --muted: #675e51;
    --line: rgba(41, 37, 30, 0.11);
    --line-strong: rgba(41, 37, 30, 0.21);
    --ochre: #8c6418;

    /* Real platform brand colors */
    --x: #0f1419;
    --x-hover: #272c30;
    --li: #0a66c2;
    --li-hover: #004182;

    /* Quiet semantic states */
    --ok: #166534;
    --ok-bg: #e7f3ea;
    --warn: #854d0e;
    --warn-bg: #faf0d7;
    --warn-line: #e4c686;
    --err: #b42318;

    --font-display: "Bricolage Grotesque", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --font-text: "Figtree", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    --font-mono: "DM Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;

    --gut: 48px;
    --r-lg: 18px;
    --r-md: 12px;
    --r-sm: 9px;
    --ease: cubic-bezier(0.2, 0.8, 0.2, 1);
  }

  *, *::before, *::after { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--ink);
    font: 400 16px/1.56 var(--font-text);
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }

  button, textarea, input { font: inherit; color: inherit; }
  svg { display: block; flex-shrink: 0; }
  img { display: block; max-width: 100%; }
  :focus-visible { outline: 2px solid var(--ochre); outline-offset: 2px; }

  .skip-link {
    position: absolute;
    left: -9999px;
    top: 12px;
    background: var(--ink);
    color: var(--card);
    padding: 8px 14px;
    border-radius: var(--r-sm);
    font-size: 14px;
    font-weight: 500;
    text-decoration: none;
    z-index: 100;
  }
  .skip-link:focus { left: 16px; }

  .wrap {
    width: min(100% - 2 * var(--gut), 1280px);
    margin: 0 auto;
  }

  /* ---------------------------------------------------------------- Top Bar */
  header.topbar {
    position: sticky;
    top: 0;
    z-index: 20;
    background: var(--bg);
    border-bottom: 1px solid var(--line);
  }

  .topbar-inner {
    height: 64px;
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 16px;
  }

  .brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    text-decoration: none;
    color: var(--ink);
    justify-self: start;
  }

  .brand-name {
    font-family: var(--font-display);
    font-size: 20px;
    font-weight: 600;
    letter-spacing: -0.025em;
    line-height: 1;
  }

  /* Segmented platform filter */
  .seg {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px;
    background: var(--surface);
    border-radius: 11px;
    justify-self: center;
  }

  .seg-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    height: 36px;
    padding: 0 13px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: var(--ink-2);
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: background-color 150ms var(--ease), color 150ms var(--ease), transform 90ms var(--ease);
  }
  .seg-btn:hover { color: var(--ink); }
  .seg-btn:active { transform: scale(0.985); }

  .seg-btn.active[data-platform="all"] {
    background: var(--card);
    color: var(--ink);
    box-shadow: 0 1px 2px rgba(41, 37, 30, 0.08);
  }

  .seg-btn.active[data-platform="x"] {
    background: var(--x);
    color: #ffffff;
  }
  .seg-btn.active[data-platform="x"] .brand-svg-x path { fill: #ffffff; }

  .seg-btn.active[data-platform="linkedin"] {
    background: var(--li);
    color: #ffffff;
  }
  .seg-btn.active[data-platform="linkedin"] .brand-svg-li path { fill: #ffffff; }

  .seg-n {
    font-family: var(--font-mono);
    font-size: 12px;
    opacity: 0.72;
    font-variant-numeric: tabular-nums;
  }

  .topbar-right {
    display: inline-flex;
    align-items: center;
    gap: 14px;
    justify-self: end;
  }

  .posted-tally {
    font-family: var(--font-mono);
    font-size: 13px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }

  /* ---------------------------------------------------------------- Buttons */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    height: 38px;
    padding: 0 14px;
    border-radius: var(--r-sm);
    border: 1px solid var(--line-strong);
    background: var(--card);
    color: var(--ink);
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    white-space: nowrap;
    transition: background-color 150ms var(--ease), border-color 150ms var(--ease), color 150ms var(--ease), transform 120ms var(--ease);
  }

  @media (hover: hover) and (pointer: fine) {
    .btn:hover {
      background: var(--surface);
      transform: translateY(-1px);
    }
  }
  .btn:active { transform: translateY(1px) scale(0.985); }

  .btn-x {
    background: var(--x);
    border-color: var(--x);
    color: #ffffff;
  }
  @media (hover: hover) and (pointer: fine) {
    .btn-x:hover { background: var(--x-hover); border-color: var(--x-hover); color: #ffffff; }
  }

  .btn-li {
    background: var(--li);
    border-color: var(--li);
    color: #ffffff;
  }
  @media (hover: hover) and (pointer: fine) {
    .btn-li:hover { background: var(--li-hover); border-color: var(--li-hover); color: #ffffff; }
  }

  .btn-sm {
    height: 34px;
    padding: 0 12px;
    font-size: 13.5px;
    border-radius: 8px;
  }

  .btn-quiet {
    background: transparent;
    border-color: transparent;
    color: var(--muted);
    padding: 0 10px;
  }
  @media (hover: hover) and (pointer: fine) {
    .btn-quiet:hover { background: var(--bg); color: var(--ink); }
  }

  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    padding: 0;
    border: 1px solid transparent;
    border-radius: 8px;
    background: transparent;
    color: var(--muted);
    cursor: pointer;
    transition: background-color 150ms var(--ease), color 150ms var(--ease), border-color 150ms var(--ease), transform 120ms var(--ease);
  }
  @media (hover: hover) and (pointer: fine) {
    .icon-btn:hover {
      background: var(--bg);
      color: var(--ink);
      transform: translateY(-1px);
    }
  }
  .icon-btn:active { transform: translateY(1px) scale(0.97); }
  .icon-btn.is-done {
    background: var(--ok-bg);
    color: var(--ok);
  }

  /* ---------------------------------------------------------------- Editorial Masthead */
  main { flex: 1 0 auto; }

  .masthead {
    padding: 28px 0 26px;
    display: grid;
    grid-template-columns: repeat(12, minmax(0, 1fr));
    gap: 24px;
    align-items: center;
  }

  .masthead-copy {
    grid-column: span 8;
  }

  .masthead h1 {
    margin: 0;
    font-family: var(--font-display);
    font-size: clamp(32px, 3.1vw, 44px);
    font-weight: 500;
    line-height: 1.08;
    letter-spacing: -0.035em;
    color: var(--ink);
  }

  .masthead-sub {
    margin: 8px 0 0;
    font-size: 16px;
    color: var(--muted);
    line-height: 1.45;
  }

  .masthead-photo {
    grid-column: span 4;
    height: 120px;
    border-radius: 14px;
    overflow: hidden;
    background: var(--surface);
  }

  .masthead-photo img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 48%;
  }

  /* ---------------------------------------------------------------- Wall of Posts */
  .wall {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 22px;
    align-items: start;
    padding-bottom: 64px;
  }

  .wall-col {
    display: flex;
    flex-direction: column;
    gap: 22px;
    min-width: 0;
  }

  /* Post Card */
  .post-card {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
    padding: 20px 22px 16px;
    display: flex;
    flex-direction: column;
    transition: transform 180ms var(--ease), border-color 180ms var(--ease), box-shadow 180ms var(--ease), opacity 180ms var(--ease), background-color 180ms var(--ease);
  }

  @media (hover: hover) and (pointer: fine) {
    .post-card:hover {
      transform: translateY(-2px);
      border-color: var(--line-strong);
      box-shadow: 0 10px 28px rgba(41, 37, 30, 0.07);
    }
  }

  .post-card.is-dragover {
    border-color: var(--ochre);
    background: #fbf5e8;
  }

  .post-card.is-posted {
    border-color: rgba(22, 101, 52, 0.28);
    opacity: 0.8;
  }
  .post-card.is-posted:hover { opacity: 1; }

  .post-card.is-skipped {
    opacity: 0.48;
  }
  .post-card.is-skipped:hover { opacity: 0.88; }

  .card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 14px;
  }

  .card-plat {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 13.5px;
    font-weight: 600;
    line-height: 1;
  }
  .card-plat.is-x { color: var(--x); }
  .card-plat.is-li { color: var(--li); }

  .card-head-right {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    font-family: var(--font-mono);
    font-size: 12px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  .status-tag {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 8px;
    border-radius: 999px;
    font-family: var(--font-text);
    font-size: 12px;
    font-weight: 500;
    line-height: 1.2;
  }
  .status-tag.is-posted { background: var(--ok-bg); color: var(--ok); }
  .status-tag.is-skipped { background: var(--surface); color: var(--ink-2); }
  .status-tag.is-privacy {
    background: var(--warn-bg);
    color: var(--warn);
    border: 1px solid var(--warn-line);
  }

  .ring-wrap {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .ring-svg {
    width: 15px;
    height: 15px;
    transform: rotate(-90deg);
  }
  .ring-track { fill: none; stroke: var(--surface); stroke-width: 2.8; }
  .ring-fill {
    fill: none;
    stroke: var(--x);
    stroke-width: 2.8;
    stroke-linecap: round;
    transition: stroke-dashoffset 140ms var(--ease), stroke 140ms var(--ease);
  }
  .ring-fill.is-warn { stroke: var(--warn); }
  .ring-fill.is-over { stroke: var(--err); }

  .c-ok { color: var(--muted); }
  .c-good { color: var(--ok); }
  .c-warn { color: var(--warn); font-weight: 500; }
  .c-over { color: var(--err); font-weight: 600; }

  /* Card body (clean live typography, click to edit in Focus Editor) */
  .card-body {
    cursor: pointer;
    border-radius: 8px;
    text-align: left;
  }

  .card-copy {
    margin: 0;
    color: var(--ink);
    font-size: 16px;
    line-height: 1.56;
    white-space: pre-wrap;
    word-break: break-word;
  }

  .post-card.is-x .card-copy {
    font-size: 16.5px;
    line-height: 1.52;
  }

  .card-copy.is-clamped {
    display: -webkit-box;
    -webkit-line-clamp: 9;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .see-more {
    display: inline-block;
    margin-top: 8px;
    font-size: 14px;
    font-weight: 500;
    color: var(--muted);
    transition: color 140ms var(--ease);
  }
  .card-body:hover .see-more { color: var(--ink); }

  .thread-more {
    margin-top: 12px;
    padding-left: 12px;
    border-left: 2px solid var(--line-strong);
    font-size: 13.5px;
    font-weight: 500;
    color: var(--muted);
  }

  /* Attached real image inside card */
  .card-media {
    margin-top: 14px;
    border-radius: var(--r-md);
    overflow: hidden;
    border: 1px solid var(--line);
    background: var(--surface);
    position: relative;
  }

  .card-media img {
    width: 100%;
    max-height: 250px;
    object-fit: cover;
    transition: transform 600ms var(--ease);
    cursor: pointer;
  }
  @media (hover: hover) and (pointer: fine) {
    .post-card:hover .card-media img { transform: scale(1.025); }
  }

  .media-clear {
    position: absolute;
    top: 8px;
    right: 8px;
    width: 28px;
    height: 28px;
    border: none;
    border-radius: 999px;
    background: rgba(41, 37, 30, 0.72);
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    opacity: 0;
    transition: opacity 140ms var(--ease), background-color 140ms var(--ease);
  }
  .card-media:hover .media-clear,
  .media-clear:focus-visible { opacity: 1; }
  .media-clear:hover { background: var(--ink); }

  /* Visual drop-slot when draft has a media_idea */
  .media-slot {
    margin-top: 14px;
    width: 100%;
    padding: 14px 16px;
    border-radius: var(--r-md);
    border: 1px dashed rgba(41, 37, 30, 0.24);
    background: #f2ece0;
    color: var(--ink-2);
    text-align: left;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 8px;
    transition: background-color 150ms var(--ease), border-color 150ms var(--ease);
  }
  .media-slot:hover {
    background: var(--surface);
    border-color: var(--ochre);
  }

  .media-slot-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 13px;
    font-weight: 500;
    color: var(--muted);
  }
  .media-slot-label {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .media-slot-cta {
    color: var(--ink);
    font-weight: 500;
  }
  .media-slot-idea {
    margin: 0;
    font-size: 13.5px;
    line-height: 1.45;
    color: var(--ink-2);
  }

  /* Card Footer */
  .card-foot {
    margin-top: 16px;
    padding-top: 13px;
    border-top: 1px solid var(--line);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .card-tools {
    display: inline-flex;
    align-items: center;
    gap: 3px;
  }

  .empty-wall {
    grid-column: 1 / -1;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
    padding: 56px 24px;
    text-align: center;
    color: var(--muted);
  }

  /* ---------------------------------------------------------------- Footer */
  footer.site-footer {
    border-top: 1px solid var(--line);
    padding: 22px 0 28px;
    font-size: 13px;
    color: var(--muted);
  }

  .footer-inner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }

  /* ---------------------------------------------------------------- Focus Editor Modal */
  .modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 60;
    background: rgba(41, 37, 30, 0.38);
    display: none;
    align-items: flex-start;
    justify-content: center;
    padding: 48px 20px;
    overflow-y: auto;
  }
  .modal-backdrop.is-open { display: flex; }

  .editor-sheet {
    width: 100%;
    max-width: 640px;
    background: var(--card);
    border: 1px solid var(--line-strong);
    border-radius: 20px;
    padding: 24px 28px 22px;
    box-shadow: 0 24px 64px rgba(41, 37, 30, 0.20);
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .editor-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--line);
  }

  .editor-head-right {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-family: var(--font-mono);
    font-size: 12.5px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  .privacy-bar {
    padding: 10px 14px;
    border-radius: var(--r-md);
    background: var(--warn-bg);
    border: 1px solid var(--warn-line);
    color: var(--warn);
    font-size: 13.5px;
    line-height: 1.45;
    display: flex;
    align-items: flex-start;
    gap: 9px;
  }
  .privacy-bar svg { margin-top: 2px; }

  textarea.post-editor {
    display: block;
    width: 100%;
    border: none;
    background: transparent;
    padding: 0;
    margin: 0;
    resize: none;
    color: var(--ink);
    font-family: var(--font-text);
    font-size: 16.5px;
    line-height: 1.62;
    min-height: 120px;
  }
  .editor-sheet.is-x textarea.post-editor {
    font-size: 18px;
    line-height: 1.54;
  }
  textarea.post-editor:focus { outline: none; }

  /* Thread editor inside modal */
  .thread-stack {
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .thread-item {
    display: grid;
    grid-template-columns: 22px minmax(0, 1fr);
    gap: 14px;
  }
  .thread-rail {
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .thread-num {
    width: 22px;
    height: 22px;
    border-radius: 999px;
    background: var(--x);
    color: #ffffff;
    font-family: var(--font-mono);
    font-size: 11.5px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-top: 3px;
  }
  .thread-line {
    width: 2px;
    flex: 1;
    background: var(--line-strong);
    margin-top: 6px;
    border-radius: 2px;
  }
  .thread-item:last-child .thread-line { display: none; }
  .thread-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 6px;
    font-family: var(--font-mono);
    font-size: 12px;
    color: var(--muted);
  }

  .editor-media-preview {
    border-radius: var(--r-md);
    overflow: hidden;
    border: 1px solid var(--line);
    background: #f2ece0;
  }
  .editor-media-preview img {
    width: 100%;
    max-height: 320px;
    object-fit: contain;
    margin: 0 auto;
  }
  .editor-media-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 12px;
    border-top: 1px solid var(--line);
    background: var(--card);
    font-size: 13px;
    color: var(--muted);
  }

  .editor-actions {
    padding-top: 16px;
    border-top: 1px solid var(--line);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .btn-row {
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }

  .btn-posted.is-active {
    background: var(--ok-bg);
    border-color: transparent;
    color: var(--ok);
  }
  .btn-skip.is-active {
    background: var(--surface);
    color: var(--ink);
  }

  details.notes {
    font-size: 13.5px;
    color: var(--muted);
  }
  details.notes summary {
    cursor: pointer;
    list-style: none;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-weight: 500;
    padding: 4px 0;
    user-select: none;
    transition: color 140ms var(--ease);
  }
  details.notes summary::-webkit-details-marker { display: none; }
  details.notes summary:hover { color: var(--ink); }
  details.notes .chev { transition: transform 160ms var(--ease); }
  details.notes[open] .chev { transform: rotate(180deg); }

  .notes-body {
    margin-top: 8px;
    padding: 14px 16px;
    border-radius: var(--r-md);
    background: var(--bg);
    color: var(--ink-2);
    line-height: 1.5;
  }
  .notes-idea {
    margin: 0 0 8px;
    font-size: 14px;
    color: var(--ink);
  }
  .notes-metric {
    display: inline-block;
    margin-bottom: 8px;
    font-family: var(--font-mono);
    font-size: 12px;
    color: var(--muted);
  }
  .notes-body ul { margin: 0; padding-left: 18px; }
  .notes-body li { margin-bottom: 5px; }

  #toast {
    position: fixed;
    bottom: 22px;
    right: 22px;
    background: var(--ink);
    color: var(--card);
    padding: 9px 15px;
    border-radius: 9px;
    font-size: 13.5px;
    font-weight: 500;
    opacity: 0;
    pointer-events: none;
    transform: translateY(6px);
    transition: opacity 160ms var(--ease), transform 160ms var(--ease);
    z-index: 999;
  }
  #toast.show { opacity: 1; transform: translateY(0); }

  /* ---------------------------------------------------------------- Responsive */
  @media (max-width: 1099px) {
    :root { --gut: 32px; }
    .wall { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
    .wall-col { gap: 20px; }
    .masthead-copy { grid-column: span 7; }
    .masthead-photo { grid-column: span 5; }
  }

  @media (max-width: 760px) {
    :root { --gut: 20px; }
    .topbar-inner {
      height: auto;
      padding: 12px 0;
      grid-template-columns: 1fr auto;
      row-gap: 10px;
    }
    .seg {
      grid-column: 1 / -1;
      order: 3;
      width: 100%;
      justify-content: stretch;
    }
    .seg-btn { flex: 1; height: 42px; }
    .posted-tally { display: none; }
    .masthead {
      padding: 22px 0 20px;
      grid-template-columns: 1fr;
      gap: 16px;
    }
    .masthead-copy, .masthead-photo { grid-column: span 1; }
    .masthead-photo { height: 112px; }
    .wall { grid-template-columns: 1fr; gap: 16px; }
    .wall-col { gap: 16px; }
    .btn, .btn-sm { height: 44px; }
    .icon-btn { width: 44px; height: 44px; }
    .modal-backdrop { padding: 16px 12px; }
    .editor-sheet { padding: 20px 18px 18px; }
  }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { transition-duration: 0.01ms !important; }
  }
</style>
</head>
<body>
<a class="skip-link" href="#wall">Skip to posts</a>

<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="#wall">
      <span class="brand-name">Worthshare</span>
    </a>

    <div class="seg" id="platform-filters" role="group" aria-label="Filter by platform">
      <button class="seg-btn active" data-platform="all" type="button">
        <span>All</span>
        <span class="seg-n" data-count="all">0</span>
      </button>
      <button class="seg-btn" data-platform="x" type="button" aria-label="X posts">
        <svg class="brand-svg-x" width="13" height="13" viewBox="0 0 251 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M149.078767,108.398529 L242.331303,0 L220.233437,0 L139.262272,94.1209195 L74.5908396,0 L0,0 L97.7958952,142.3275 L0,256 L22.0991185,256 L107.606755,156.605109 L175.904525,256 L250.495364,256 L149.07334,108.398529 L149.078767,108.398529 Z M118.810995,143.581438 L108.902233,129.408828 L30.0617399,16.6358981 L64.0046968,16.6358981 L127.629893,107.647252 L137.538655,121.819862 L220.243874,240.120681 L186.300917,240.120681 L118.810995,143.586865 L118.810995,143.581438 Z" fill="#0f1419"/></svg>
        <span class="seg-n" data-count="x">0</span>
      </button>
      <button class="seg-btn" data-platform="linkedin" type="button" aria-label="LinkedIn posts">
        <svg class="brand-svg-li" width="14" height="14" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M218.123122,218.127392 L180.191928,218.127392 L180.191928,158.724263 C180.191928,144.559023 179.939053,126.323993 160.463756,126.323993 C140.707926,126.323993 137.685284,141.757585 137.685284,157.692986 L137.685284,218.123441 L99.7540894,218.123441 L99.7540894,95.9665207 L136.168036,95.9665207 L136.168036,112.660562 L136.677736,112.660562 C144.102746,99.9650027 157.908637,92.3824528 172.605689,92.9280076 C211.050535,92.9280076 218.138927,118.216023 218.138927,151.114151 L218.123122,218.127392 Z M56.9550587,79.2685282 C44.7981969,79.2707099 34.9413443,69.4171797 34.9391618,57.260052 C34.93698,45.1029244 44.7902948,35.2458562 56.9471566,35.2436736 C69.1040185,35.2414916 78.9608713,45.0950217 78.963054,57.2521493 C78.9641017,63.090208 76.6459976,68.6895714 72.5186979,72.8184433 C68.3913982,76.9473153 62.7929898,79.26748 56.9550587,79.2685282 M75.9206558,218.127392 L37.94995,218.127392 L37.94995,95.9665207 L75.9206558,95.9665207 L75.9206558,218.127392 Z M237.033403,0.0182577091 L18.8895249,0.0182577091 C8.57959469,-0.0980923971 0.124827038,8.16056231 -0.001,18.4706066 L-0.001,237.524091 C0.120519052,247.839103 8.57460631,256.105934 18.8895249,255.9977 L237.033403,255.9977 C247.368728,256.125818 255.855922,247.859464 255.999,237.524091 L255.999,18.4548016 C255.851624,8.12438979 247.363742,-0.133792868 237.033403,0.000790807055" fill="#0A66C2"/></svg>
        <span class="seg-n" data-count="linkedin">0</span>
      </button>
    </div>

    <div class="topbar-right">
      <span class="posted-tally" id="posted-tally">0 / 0 posted</span>
      <button class="btn btn-sm" id="export-btn" type="button">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3m9 12v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/></svg>
        <span>Export log</span>
      </button>
    </div>
  </div>
</header>

<main class="wrap">
  <section class="masthead" aria-labelledby="wall-title">
    <div class="masthead-copy">
      <h1 id="wall-title">Post wall</h1>
      <p class="masthead-sub" id="wall-sub"></p>
    </div>
    __MASTHEAD_PHOTO_HTML__
  </section>

  <section id="wall" class="wall" aria-label="Post wall"></section>
</main>

<footer class="site-footer">
  <div class="wrap footer-inner">
    <span>Worthshare Studio · Edits stay in your browser</span>
    <span>Photograph via Wikimedia Commons · X and LinkedIn marks belong to their respective owners</span>
  </div>
</footer>

<div class="modal-backdrop" id="editor-modal" role="dialog" aria-modal="true" aria-label="Edit post">
  <div class="editor-sheet" id="editor-sheet"></div>
</div>

<input type="file" id="image-picker" accept="image/*" hidden />
<div id="toast" role="status" aria-live="polite"></div>

<script id="worthshare-data" type="application/json">__WORTHSHARE_JSON__</script>
<script>
(function () {
  const DATA = JSON.parse(document.getElementById("worthshare-data").textContent);
  const STORAGE_KEY = "worthshare_studio_" + (DATA.generated_at || "latest");

  const SVG = {
    xDark: '<svg class="brand-svg-x" width="15" height="15" viewBox="0 0 251 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M149.078767,108.398529 L242.331303,0 L220.233437,0 L139.262272,94.1209195 L74.5908396,0 L0,0 L97.7958952,142.3275 L0,256 L22.0991185,256 L107.606755,156.605109 L175.904525,256 L250.495364,256 L149.07334,108.398529 L149.078767,108.398529 Z M118.810995,143.581438 L108.902233,129.408828 L30.0617399,16.6358981 L64.0046968,16.6358981 L127.629893,107.647252 L137.538655,121.819862 L220.243874,240.120681 L186.300917,240.120681 L118.810995,143.586865 L118.810995,143.581438 Z" fill="#0f1419"/></svg>',
    xWhite: '<svg class="brand-svg-x" width="13" height="13" viewBox="0 0 251 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M149.078767,108.398529 L242.331303,0 L220.233437,0 L139.262272,94.1209195 L74.5908396,0 L0,0 L97.7958952,142.3275 L0,256 L22.0991185,256 L107.606755,156.605109 L175.904525,256 L250.495364,256 L149.07334,108.398529 L149.078767,108.398529 Z M118.810995,143.581438 L108.902233,129.408828 L30.0617399,16.6358981 L64.0046968,16.6358981 L127.629893,107.647252 L137.538655,121.819862 L220.243874,240.120681 L186.300917,240.120681 L118.810995,143.586865 L118.810995,143.581438 Z" fill="#ffffff"/></svg>',
    liColor: '<svg class="brand-svg-li" width="16" height="16" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M218.123122,218.127392 L180.191928,218.127392 L180.191928,158.724263 C180.191928,144.559023 179.939053,126.323993 160.463756,126.323993 C140.707926,126.323993 137.685284,141.757585 137.685284,157.692986 L137.685284,218.123441 L99.7540894,218.123441 L99.7540894,95.9665207 L136.168036,95.9665207 L136.168036,112.660562 L136.677736,112.660562 C144.102746,99.9650027 157.908637,92.3824528 172.605689,92.9280076 C211.050535,92.9280076 218.138927,118.216023 218.138927,151.114151 L218.123122,218.127392 Z M56.9550587,79.2685282 C44.7981969,79.2707099 34.9413443,69.4171797 34.9391618,57.260052 C34.93698,45.1029244 44.7902948,35.2458562 56.9471566,35.2436736 C69.1040185,35.2414916 78.9608713,45.0950217 78.963054,57.2521493 C78.9641017,63.090208 76.6459976,68.6895714 72.5186979,72.8184433 C68.3913982,76.9473153 62.7929898,79.26748 56.9550587,79.2685282 M75.9206558,218.127392 L37.94995,218.127392 L37.94995,95.9665207 L75.9206558,95.9665207 L75.9206558,218.127392 Z M237.033403,0.0182577091 L18.8895249,0.0182577091 C8.57959469,-0.0980923971 0.124827038,8.16056231 -0.001,18.4706066 L-0.001,237.524091 C0.120519052,247.839103 8.57460631,256.105934 18.8895249,255.9977 L237.033403,255.9977 C247.368728,256.125818 255.855922,247.859464 255.999,237.524091 L255.999,18.4548016 C255.851624,8.12438979 247.363742,-0.133792868 237.033403,0.000790807055" fill="#0A66C2"/></svg>',
    liWhite: '<svg class="brand-svg-li" width="14" height="14" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M218.123122,218.127392 L180.191928,218.127392 L180.191928,158.724263 C180.191928,144.559023 179.939053,126.323993 160.463756,126.323993 C140.707926,126.323993 137.685284,141.757585 137.685284,157.692986 L137.685284,218.123441 L99.7540894,218.123441 L99.7540894,95.9665207 L136.168036,95.9665207 L136.168036,112.660562 L136.677736,112.660562 C144.102746,99.9650027 157.908637,92.3824528 172.605689,92.9280076 C211.050535,92.9280076 218.138927,118.216023 218.138927,151.114151 L218.123122,218.127392 Z M56.9550587,79.2685282 C44.7981969,79.2707099 34.9413443,69.4171797 34.9391618,57.260052 C34.93698,45.1029244 44.7902948,35.2458562 56.9471566,35.2436736 C69.1040185,35.2414916 78.9608713,45.0950217 78.963054,57.2521493 C78.9641017,63.090208 76.6459976,68.6895714 72.5186979,72.8184433 C68.3913982,76.9473153 62.7929898,79.26748 56.9550587,79.2685282 M75.9206558,218.127392 L37.94995,218.127392 L37.94995,95.9665207 L75.9206558,95.9665207 L75.9206558,218.127392 Z M237.033403,0.0182577091 L18.8895249,0.0182577091 C8.57959469,-0.0980923971 0.124827038,8.16056231 -0.001,18.4706066 L-0.001,237.524091 C0.120519052,247.839103 8.57460631,256.105934 18.8895249,255.9977 L237.033403,255.9977 C247.368728,256.125818 255.855922,247.859464 255.999,237.524091 L255.999,18.4548016 C255.851624,8.12438979 247.363742,-0.133792868 237.033403,0.000790807055" fill="#ffffff"/></svg>',
    copy: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>',
    check: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    checkSm: '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    image: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/></svg>',
    close: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    left: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>',
    right: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>',
    alert: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3M12 9v4m0 4h.01"/></svg>',
    chevron: '<svg class="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  };

  const METRIC_LABELS = {
    laugh_share: "Laugh / share",
    war_story_replies: "War-story replies",
    reply_debate: "Reply debate",
    bookmark_save: "Bookmark / save",
    product_curiosity: "Product curiosity",
  };

  let savedState = {};
  try {
    savedState = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (e) {
    savedState = {};
  }

  let activePlatform = "all";
  let editingId = null;
  let pendingImageDraftId = null;
  let toastTimer = null;
  let lastColCount = 0;

  function persist() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(savedState));
    } catch (e) {
      showToast("Browser storage full — image kept for this session");
    }
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2000);
  }

  async function copyText(text, label, btnEl, resetHtml) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    showToast(label || "Copied");
    if (btnEl && resetHtml) {
      clearTimeout(btnEl._copyTimer);
      btnEl.innerHTML = SVG.check + (btnEl.classList.contains("icon-btn") ? "" : "<span>Copied</span>");
      btnEl._copyTimer = setTimeout(() => {
        btnEl.innerHTML = resetHtml;
      }, 1500);
    }
  }

  function formatLongDate(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    return d.toLocaleDateString("en-US", { month: "long", day: "numeric" });
  }

  function formatMetric(key) {
    if (!key) return "";
    return METRIC_LABELS[key] || String(key).replace(/_/g, " ");
  }

  function isPrivacyFlagged(note) {
    return Boolean(note && String(note).trim() && String(note).trim().toLowerCase() !== "public-safe");
  }

  function getOriginalPosts(d) {
    if (d.format === "thread" && Array.isArray(d.thread_posts) && d.thread_posts.length > 0) {
      return d.thread_posts.slice();
    }
    return [d.content || ""];
  }

  function getInitialImage(d) {
    return d._embedded_image || d.image_url || d.image || "";
  }

  function getCurrentState(d) {
    const orig = getOriginalPosts(d);
    const st = savedState[d.id] || {};
    return {
      posts: Array.isArray(st.posts) && st.posts.length === orig.length ? st.posts : orig.slice(),
      status: st.status || d.status || "draft",
      image: Object.prototype.hasOwnProperty.call(st, "image") ? st.image : getInitialImage(d),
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
    ta.style.height = Math.max(96, ta.scrollHeight + 2) + "px";
  }

  function linkedinHookLen(text) {
    const clean = (text || "").replace(/\r\n/g, "\n").trim();
    if (!clean) return 0;
    const firstBlock = clean.split(/\n\s*\n/)[0] || clean;
    return firstBlock.split("\n").slice(0, 2).join("\n").length;
  }

  function xRingHtml(len) {
    const r = 6;
    const circ = 2 * Math.PI * r;
    const offset = circ * (1 - Math.min(len / 280, 1));
    const cls = len > 280 ? "is-over" : (len > 250 ? "is-warn" : "");
    const txtCls = len > 280 ? "c-over" : (len > 250 ? "c-warn" : "c-ok");
    return `<span class="ring-wrap">` +
      `<svg class="ring-svg" viewBox="0 0 16 16" aria-hidden="true">` +
      `<circle class="ring-track" cx="8" cy="8" r="${r}"/>` +
      `<circle class="ring-fill ${cls}" cx="8" cy="8" r="${r}" stroke-dasharray="${circ.toFixed(2)}" stroke-dashoffset="${offset.toFixed(2)}"/>` +
      `</svg>` +
      `<span class="${txtCls}">${len}/280</span>` +
      `</span>`;
  }

  function linkedinCompactMetaHtml(text) {
    const hook = linkedinHookLen(text);
    const hookCls = hook > 210 ? "c-warn" : "c-good";
    return `<span class="${hookCls}">Hook ${hook}/210</span>`;
  }

  function linkedinFullMetaHtml(text) {
    const len = text.length;
    const hook = linkedinHookLen(text);
    const hookCls = hook > 210 ? "c-warn" : "c-good";
    const totalCls = len > 3000 ? "c-over" : "c-ok";
    return `<span class="${hookCls}">Hook ${hook}/210</span><span>·</span><span class="${totalCls}">${len.toLocaleString()} chars</span>`;
  }

  function getVisibleDrafts() {
    return (DATA.drafts || []).filter((d) => {
      if (activePlatform !== "all" && d.platform !== activePlatform) return false;
      return true;
    });
  }

  function getColumnCount() {
    const w = window.innerWidth;
    if (w >= 1100) return 3;
    if (w >= 761) return 2;
    return 1;
  }

  function compressImageFile(file, callback) {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const maxW = 1280;
        const scale = img.width > maxW ? maxW / img.width : 1;
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, w, h);
        try {
          const out = canvas.toDataURL("image/jpeg", 0.85);
          callback(out);
        } catch (e) {
          callback(reader.result);
        }
      };
      img.onerror = () => callback(reader.result);
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  function attachFileToDraft(d, file) {
    if (!file || !file.type || !file.type.startsWith("image/")) {
      showToast("Drop a PNG, JPG, or WebP image");
      return;
    }
    compressImageFile(file, (dataUrl) => {
      setDraftState(d.id, { image: dataUrl }, d);
      renderWall();
      if (editingId === d.id) renderModal();
      showToast("Image attached");
    });
  }

  function triggerImagePick(draftId) {
    pendingImageDraftId = draftId;
    const input = document.getElementById("image-picker");
    input.value = "";
    input.click();
  }

  function estimateCardWeight(d) {
    const st = getCurrentState(d);
    const isLi = d.platform === "linkedin";
    const text = st.posts[0] || "";
    const lineEst = isLi
      ? Math.min(9, Math.max(3, Math.ceil(text.length / 46) + (text.split("\n").length - 1) * 0.5))
      : Math.max(2, Math.ceil(text.length / 44) + (text.split("\n").length - 1) * 0.6);
    const textWeight = lineEst * 25;
    const mediaWeight = st.image ? 240 : (d.media_idea && String(d.media_idea).trim() ? 130 : 0);
    const threadWeight = (!isLi && d.format === "thread" && st.posts.length > 1) ? 45 : 0;
    const moreWeight = (isLi && text.length > 380) ? 28 : 0;
    return 120 + textWeight + mediaWeight + threadWeight + moreWeight;
  }

  function balanceIntoColumns(drafts, colCount) {
    if (colCount <= 1) return [drafts.slice()];
    const items = drafts.map((d, idx) => ({ d, idx, w: estimateCardWeight(d) }));
    const sorted = items.slice().sort((a, b) => b.w - a.w);
    const buckets = Array.from({ length: colCount }, () => []);
    const sums = Array(colCount).fill(0);

    for (const item of sorted) {
      let best = 0;
      for (let i = 1; i < colCount; i++) {
        if (sums[i] < sums[best]) best = i;
      }
      buckets[best].push(item);
      sums[best] += item.w;
    }

    // Local 2-opt refinement to tighten bottom alignment across columns
    const spread = () => Math.max(...sums) - Math.min(...sums);
    for (let pass = 0; pass < 8; pass++) {
      let improved = false;
      for (let a = 0; a < colCount; a++) {
        for (let b = a + 1; b < colCount; b++) {
          for (let ia = 0; ia < buckets[a].length; ia++) {
            for (let ib = 0; ib < buckets[b].length; ib++) {
              const cur = spread();
              const itemA = buckets[a][ia];
              const itemB = buckets[b][ib];
              sums[a] = sums[a] - itemA.w + itemB.w;
              sums[b] = sums[b] - itemB.w + itemA.w;
              if (spread() < cur - 1) {
                buckets[a][ia] = itemB;
                buckets[b][ib] = itemA;
                improved = true;
              } else {
                sums[a] = sums[a] - itemB.w + itemA.w;
                sums[b] = sums[b] - itemA.w + itemB.w;
              }
            }
          }
        }
      }
      if (!improved) break;
    }

    // Preserve natural reading order within each column, and order columns left-to-right
    buckets.forEach((b) => b.sort((x, y) => x.idx - y.idx));
    buckets.sort((a, b) => (a[0] ? a[0].idx : 999) - (b[0] ? b[0].idx : 999));
    return buckets.map((b) => b.map((x) => x.d));
  }

  function publishDraft(d) {
    const st = getCurrentState(d);
    const isLi = d.platform === "linkedin";
    const first = st.posts[0] || "";
    if (!isLi) {
      window.open("https://x.com/intent/tweet?text=" + encodeURIComponent(first), "_blank", "noopener,noreferrer");
    } else {
      copyText(first, "Copied & opening LinkedIn");
      window.open("https://www.linkedin.com/feed/?shareActive=true&text=" + encodeURIComponent(first), "_blank", "noopener,noreferrer");
    }
  }

  function renderHeaderMeta() {
    const drafts = DATA.drafts || [];
    let xCount = 0, liCount = 0, posted = 0;
    for (const d of drafts) {
      if (d.platform === "linkedin") liCount++;
      else xCount++;
      if (getCurrentState(d).status === "posted") posted++;
    }
    document.querySelector('[data-count="all"]').textContent = String(drafts.length);
    document.querySelector('[data-count="x"]').textContent = String(xCount);
    document.querySelector('[data-count="linkedin"]').textContent = String(liCount);
    document.getElementById("posted-tally").textContent = `${posted} / ${drafts.length} posted`;

    const dateLabel = formatLongDate(DATA.generated_at);
    document.getElementById("wall-title").textContent = dateLabel ? `${dateLabel} drafts` : "Post wall";

    const parts = [];
    if (xCount) parts.push(`${xCount} on X`);
    if (liCount) parts.push(`${liCount} on LinkedIn`);
    document.getElementById("wall-sub").textContent = parts.length
      ? parts.join(" · ")
      : "No drafts in this batch.";
  }

  function buildCard(d) {
    const st = getCurrentState(d);
    const isLi = d.platform === "linkedin";
    const isThread = !isLi && d.format === "thread" && st.posts.length > 1;
    const text = st.posts[0] || "";
    const shouldClamp = isLi && text.length > 380;

    const card = document.createElement("article");
    card.className = "post-card " + (isLi ? "is-li" : "is-x") +
      (st.status === "posted" ? " is-posted" : "") +
      (st.status === "skipped" ? " is-skipped" : "");
    card.dataset.id = d.id;

    // Drag & drop image directly onto any card
    card.addEventListener("dragover", (e) => {
      e.preventDefault();
      card.classList.add("is-dragover");
    });
    card.addEventListener("dragleave", () => card.classList.remove("is-dragover"));
    card.addEventListener("drop", (e) => {
      e.preventDefault();
      card.classList.remove("is-dragover");
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (file) attachFileToDraft(d, file);
    });

    // Header row
    const head = document.createElement("div");
    head.className = "card-head";

    const plat = document.createElement("div");
    plat.className = "card-plat " + (isLi ? "is-li" : "is-x");
    if (isLi) {
      plat.innerHTML = SVG.liColor + "<span>LinkedIn</span>";
    } else if (isThread) {
      plat.innerHTML = SVG.xDark + `<span>Thread · ${st.posts.length}</span>`;
    } else {
      plat.innerHTML = SVG.xDark;
      plat.setAttribute("aria-label", "X");
    }
    head.appendChild(plat);

    const right = document.createElement("div");
    right.className = "card-head-right";

    if (st.status === "posted") {
      const tag = document.createElement("span");
      tag.className = "status-tag is-posted";
      tag.innerHTML = SVG.checkSm + "<span>Posted</span>";
      right.appendChild(tag);
    } else if (st.status === "skipped") {
      const tag = document.createElement("span");
      tag.className = "status-tag is-skipped";
      tag.textContent = "Skipped";
      right.appendChild(tag);
    } else if (isPrivacyFlagged(d.privacy_note)) {
      const tag = document.createElement("span");
      tag.className = "status-tag is-privacy";
      tag.textContent = "Privacy";
      tag.title = d.privacy_note;
      right.appendChild(tag);
    }

    const counter = document.createElement("span");
    if (isLi) {
      counter.innerHTML = linkedinCompactMetaHtml(text);
    } else if (isThread) {
      counter.textContent = `${st.posts.length} posts`;
    } else {
      counter.innerHTML = xRingHtml(text.length);
    }
    right.appendChild(counter);
    head.appendChild(right);
    card.appendChild(head);

    // Body copy (click or Enter opens Focus Editor)
    const body = document.createElement("div");
    body.className = "card-body";
    body.setAttribute("role", "button");
    body.setAttribute("tabindex", "0");
    body.setAttribute("aria-label", "Edit draft");

    const p = document.createElement("p");
    p.className = "card-copy" + (shouldClamp ? " is-clamped" : "");
    p.textContent = text;
    body.appendChild(p);

    if (shouldClamp) {
      const more = document.createElement("span");
      more.className = "see-more";
      more.textContent = "See more";
      body.appendChild(more);
    }

    if (isThread) {
      const tMore = document.createElement("div");
      tMore.className = "thread-more";
      tMore.textContent = `+ ${st.posts.length - 1} more in thread`;
      body.appendChild(tMore);
    }

    body.addEventListener("click", () => openModal(d.id));
    body.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openModal(d.id);
      }
    });
    card.appendChild(body);

    // Attached image OR media_idea visual drop-slot
    if (st.image) {
      const media = document.createElement("div");
      media.className = "card-media";
      const img = document.createElement("img");
      img.src = st.image;
      img.alt = d.media_idea || "Post visual attachment";
      img.addEventListener("click", () => openModal(d.id));
      media.appendChild(img);

      const clearBtn = document.createElement("button");
      clearBtn.type = "button";
      clearBtn.className = "media-clear";
      clearBtn.setAttribute("aria-label", "Remove image");
      clearBtn.innerHTML = SVG.close;
      clearBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        setDraftState(d.id, { image: "" }, d);
        renderWall();
        showToast("Image removed");
      });
      media.appendChild(clearBtn);
      card.appendChild(media);
    } else if (d.media_idea && String(d.media_idea).trim()) {
      const slot = document.createElement("button");
      slot.type = "button";
      slot.className = "media-slot";
      slot.innerHTML =
        `<span class="media-slot-top">` +
          `<span class="media-slot-label">${SVG.image}<span>Image</span></span>` +
          `<span class="media-slot-cta">Drop or add</span>` +
        `</span>`;
      const ideaP = document.createElement("p");
      ideaP.className = "media-slot-idea";
      ideaP.textContent = d.media_idea;
      slot.appendChild(ideaP);
      slot.addEventListener("click", () => triggerImagePick(d.id));
      card.appendChild(slot);
    }

    // Quiet 1-row footer
    const foot = document.createElement("div");
    foot.className = "card-foot";

    const postBtn = document.createElement("button");
    postBtn.type = "button";
    postBtn.className = "btn btn-sm " + (isLi ? "btn-li" : "btn-x");
    postBtn.innerHTML = (isLi ? SVG.liWhite : SVG.xWhite) + "<span>Post</span>";
    postBtn.addEventListener("click", () => publishDraft(d));
    foot.appendChild(postBtn);

    const tools = document.createElement("div");
    tools.className = "card-tools";

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn btn-sm btn-quiet";
    const copyReset = SVG.copy + "<span>Copy</span>";
    copyBtn.innerHTML = copyReset;
    copyBtn.addEventListener("click", () => {
      const posts = getCurrentState(d).posts;
      const full = isThread ? posts.join("\n\n---\n\n") : (posts[0] || "");
      copyText(full, "Copied", copyBtn, copyReset);
    });
    tools.appendChild(copyBtn);

    const imgBtn = document.createElement("button");
    imgBtn.type = "button";
    imgBtn.className = "icon-btn";
    imgBtn.setAttribute("aria-label", st.image ? "Replace image" : "Attach image");
    imgBtn.title = st.image ? "Replace image" : "Attach image";
    imgBtn.innerHTML = SVG.image;
    imgBtn.addEventListener("click", () => triggerImagePick(d.id));
    tools.appendChild(imgBtn);

    const doneBtn = document.createElement("button");
    doneBtn.type = "button";
    doneBtn.className = "icon-btn" + (st.status === "posted" ? " is-done" : "");
    doneBtn.setAttribute("aria-label", st.status === "posted" ? "Unmark posted" : "Mark posted");
    doneBtn.title = st.status === "posted" ? "Posted" : "Mark posted";
    doneBtn.innerHTML = SVG.check;
    doneBtn.addEventListener("click", () => {
      const next = st.status === "posted" ? "draft" : "posted";
      setDraftState(d.id, { status: next }, d);
      renderWall();
      showToast(next === "posted" ? "Marked posted" : "Moved back to drafts");
    });
    tools.appendChild(doneBtn);

    foot.appendChild(tools);
    card.appendChild(foot);
    return card;
  }

  function renderWall() {
    renderHeaderMeta();
    const wall = document.getElementById("wall");
    wall.innerHTML = "";
    const visible = getVisibleDrafts();

    if (!visible.length) {
      wall.innerHTML = '<div class="empty-wall">No posts match this filter.</div>';
      return;
    }

    const colCount = getColumnCount();
    lastColCount = colCount;
    const balanced = balanceIntoColumns(visible, colCount);
    for (const colItems of balanced) {
      const col = document.createElement("div");
      col.className = "wall-col";
      for (const d of colItems) {
        col.appendChild(buildCard(d));
      }
      wall.appendChild(col);
    }
  }

  /* ---------------------------------------------------------------- Focus Editor Modal */
  function openModal(id) {
    editingId = id;
    const modal = document.getElementById("editor-modal");
    modal.classList.add("is-open");
    document.body.style.overflow = "hidden";
    renderModal();
  }

  function closeModal() {
    editingId = null;
    const modal = document.getElementById("editor-modal");
    modal.classList.remove("is-open");
    document.body.style.overflow = "";
    renderWall();
  }

  function renderModal() {
    const visible = getVisibleDrafts();
    const idx = visible.findIndex((x) => x.id === editingId);
    const d = idx >= 0 ? visible[idx] : (DATA.drafts || []).find((x) => x.id === editingId);
    if (!d) { closeModal(); return; }

    const st = getCurrentState(d);
    const isLi = d.platform === "linkedin";
    const isThread = !isLi && d.format === "thread" && st.posts.length > 1;

    const sheet = document.getElementById("editor-sheet");
    sheet.className = "editor-sheet " + (isLi ? "is-li" : "is-x");
    sheet.innerHTML = "";

    // Top row
    const head = document.createElement("div");
    head.className = "editor-head";

    const plat = document.createElement("div");
    plat.className = "card-plat " + (isLi ? "is-li" : "is-x");
    if (isLi) {
      plat.innerHTML = SVG.liColor + "<span>LinkedIn</span>";
    } else if (isThread) {
      plat.innerHTML = SVG.xDark + `<span>Thread · ${st.posts.length}</span>`;
    } else {
      plat.innerHTML = SVG.xDark;
      plat.setAttribute("aria-label", "X");
    }
    head.appendChild(plat);

    const right = document.createElement("div");
    right.className = "editor-head-right";

    const resetBtn = document.createElement("button");
    resetBtn.type = "button";
    resetBtn.className = "btn btn-sm btn-quiet";
    resetBtn.textContent = "Reset";
    resetBtn.style.display = isEdited(d) ? "inline-flex" : "none";
    resetBtn.addEventListener("click", () => {
      setDraftState(d.id, { posts: getOriginalPosts(d) }, d);
      renderModal();
      showToast("Reset to original");
    });
    right.appendChild(resetBtn);

    const counterSlot = document.createElement("span");
    counterSlot.style.display = "inline-flex";
    counterSlot.style.alignItems = "center";
    counterSlot.style.gap = "8px";
    if (!isThread) {
      counterSlot.innerHTML = isLi ? linkedinFullMetaHtml(st.posts[0] || "") : xRingHtml((st.posts[0] || "").length);
    }
    right.appendChild(counterSlot);

    if (visible.length > 1) {
      const prevBtn = document.createElement("button");
      prevBtn.type = "button";
      prevBtn.className = "icon-btn";
      prevBtn.setAttribute("aria-label", "Previous draft");
      prevBtn.disabled = idx <= 0;
      prevBtn.style.opacity = idx <= 0 ? "0.3" : "1";
      prevBtn.innerHTML = SVG.left;
      prevBtn.addEventListener("click", () => {
        if (idx > 0) { editingId = visible[idx - 1].id; renderModal(); }
      });

      const nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "icon-btn";
      nextBtn.setAttribute("aria-label", "Next draft");
      nextBtn.disabled = idx >= visible.length - 1;
      nextBtn.style.opacity = idx >= visible.length - 1 ? "0.3" : "1";
      nextBtn.innerHTML = SVG.right;
      nextBtn.addEventListener("click", () => {
        if (idx < visible.length - 1) { editingId = visible[idx + 1].id; renderModal(); }
      });
      right.appendChild(prevBtn);
      right.appendChild(nextBtn);
    }

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "icon-btn";
    closeBtn.setAttribute("aria-label", "Close editor");
    closeBtn.innerHTML = SVG.close;
    closeBtn.addEventListener("click", closeModal);
    right.appendChild(closeBtn);

    head.appendChild(right);
    sheet.appendChild(head);

    // Privacy banner if flagged
    if (isPrivacyFlagged(d.privacy_note)) {
      const bar = document.createElement("div");
      bar.className = "privacy-bar";
      bar.innerHTML = SVG.alert;
      const span = document.createElement("span");
      span.textContent = d.privacy_note;
      bar.appendChild(span);
      sheet.appendChild(bar);
    }

    // Editor body
    if (isThread) {
      const stack = document.createElement("div");
      stack.className = "thread-stack";
      st.posts.forEach((postText, pIdx) => {
        const item = document.createElement("div");
        item.className = "thread-item";

        const rail = document.createElement("div");
        rail.className = "thread-rail";
        rail.innerHTML = `<span class="thread-num">${pIdx + 1}</span><span class="thread-line"></span>`;
        item.appendChild(rail);

        const body = document.createElement("div");
        const ta = document.createElement("textarea");
        ta.className = "post-editor";
        ta.setAttribute("aria-label", `Post ${pIdx + 1} of ${st.posts.length}`);
        ta.value = postText;
        body.appendChild(ta);

        const foot = document.createElement("div");
        foot.className = "thread-foot";
        const countEl = document.createElement("span");
        countEl.innerHTML = xRingHtml(postText.length);
        const copyOne = document.createElement("button");
        copyOne.type = "button";
        copyOne.className = "btn btn-sm btn-quiet";
        copyOne.textContent = "Copy";
        copyOne.addEventListener("click", () => {
          copyText(getCurrentState(d).posts[pIdx] || "", `Copied post ${pIdx + 1}`);
        });
        foot.appendChild(countEl);
        foot.appendChild(copyOne);
        body.appendChild(foot);

        ta.addEventListener("input", () => {
          autoResize(ta);
          const cur = getCurrentState(d).posts.slice();
          cur[pIdx] = ta.value;
          setDraftState(d.id, { posts: cur }, d);
          countEl.innerHTML = xRingHtml(ta.value.length);
          resetBtn.style.display = isEdited(d) ? "inline-flex" : "none";
        });

        item.appendChild(body);
        stack.appendChild(item);
        requestAnimationFrame(() => autoResize(ta));
      });
      sheet.appendChild(stack);
    } else {
      const ta = document.createElement("textarea");
      ta.className = "post-editor";
      ta.setAttribute("aria-label", "Draft text");
      ta.value = st.posts[0] || "";
      sheet.appendChild(ta);

      ta.addEventListener("input", () => {
        autoResize(ta);
        setDraftState(d.id, { posts: [ta.value] }, d);
        counterSlot.innerHTML = isLi ? linkedinFullMetaHtml(ta.value) : xRingHtml(ta.value.length);
        resetBtn.style.display = isEdited(d) ? "inline-flex" : "none";
      });
      requestAnimationFrame(() => autoResize(ta));
    }

    // Image attachment area inside editor
    if (st.image) {
      const preview = document.createElement("div");
      preview.className = "editor-media-preview";
      const img = document.createElement("img");
      img.src = st.image;
      img.alt = d.media_idea || "Post visual attachment";
      preview.appendChild(img);

      const bar = document.createElement("div");
      bar.className = "editor-media-bar";
      bar.innerHTML = "<span>Attached image</span>";
      const barBtns = document.createElement("div");
      barBtns.className = "btn-row";

      const swapBtn = document.createElement("button");
      swapBtn.type = "button";
      swapBtn.className = "btn btn-sm btn-quiet";
      swapBtn.textContent = "Replace";
      swapBtn.addEventListener("click", () => triggerImagePick(d.id));

      const remBtn = document.createElement("button");
      remBtn.type = "button";
      remBtn.className = "btn btn-sm btn-quiet";
      remBtn.textContent = "Remove";
      remBtn.addEventListener("click", () => {
        setDraftState(d.id, { image: "" }, d);
        renderModal();
        showToast("Image removed");
      });

      barBtns.appendChild(swapBtn);
      barBtns.appendChild(remBtn);
      bar.appendChild(barBtns);
      preview.appendChild(bar);
      sheet.appendChild(preview);
    } else if (d.media_idea && String(d.media_idea).trim()) {
      const slot = document.createElement("button");
      slot.type = "button";
      slot.className = "media-slot";
      slot.style.marginTop = "0";
      slot.innerHTML =
        `<span class="media-slot-top">` +
          `<span class="media-slot-label">${SVG.image}<span>Image</span></span>` +
          `<span class="media-slot-cta">Drop, paste, or add</span>` +
        `</span>`;
      const ideaP = document.createElement("p");
      ideaP.className = "media-slot-idea";
      ideaP.textContent = d.media_idea;
      slot.appendChild(ideaP);
      slot.addEventListener("click", () => triggerImagePick(d.id));
      sheet.appendChild(slot);
    }

    // Action footer
    const actions = document.createElement("div");
    actions.className = "editor-actions";

    const leftBtns = document.createElement("div");
    leftBtns.className = "btn-row";

    const pubBtn = document.createElement("button");
    pubBtn.type = "button";
    pubBtn.className = "btn " + (isLi ? "btn-li" : "btn-x");
    pubBtn.innerHTML = (isLi ? SVG.liWhite : SVG.xWhite) +
      `<span>${isLi ? "Post on LinkedIn" : (isThread ? "Open Post 1 on X" : "Post on X")}</span>`;
    pubBtn.addEventListener("click", () => publishDraft(d));
    leftBtns.appendChild(pubBtn);

    const copyLabel = isThread ? "Copy thread" : "Copy";
    const copyReset = SVG.copy + `<span>${copyLabel}</span>`;
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn";
    copyBtn.innerHTML = copyReset;
    copyBtn.addEventListener("click", () => {
      const posts = getCurrentState(d).posts;
      const text = isThread ? posts.join("\n\n---\n\n") : (posts[0] || "");
      copyText(text, "Copied", copyBtn, copyReset);
    });
    leftBtns.appendChild(copyBtn);

    if (!st.image && !(d.media_idea && String(d.media_idea).trim())) {
      const addImgBtn = document.createElement("button");
      addImgBtn.type = "button";
      addImgBtn.className = "icon-btn";
      addImgBtn.setAttribute("aria-label", "Attach image");
      addImgBtn.title = "Attach image";
      addImgBtn.innerHTML = SVG.image;
      addImgBtn.addEventListener("click", () => triggerImagePick(d.id));
      leftBtns.appendChild(addImgBtn);
    }
    actions.appendChild(leftBtns);

    const rightBtns = document.createElement("div");
    rightBtns.className = "btn-row";

    const skipBtn = document.createElement("button");
    skipBtn.type = "button";
    skipBtn.className = "btn btn-quiet btn-skip" + (st.status === "skipped" ? " is-active" : "");
    skipBtn.textContent = st.status === "skipped" ? "Skipped" : "Skip";
    skipBtn.addEventListener("click", () => {
      const next = st.status === "skipped" ? "draft" : "skipped";
      setDraftState(d.id, { status: next }, d);
      renderModal();
    });
    rightBtns.appendChild(skipBtn);

    const postedBtn = document.createElement("button");
    postedBtn.type = "button";
    postedBtn.className = "btn btn-quiet btn-posted" + (st.status === "posted" ? " is-active" : "");
    postedBtn.innerHTML = (st.status === "posted" ? SVG.check : "") + `<span>${st.status === "posted" ? "Posted" : "Mark posted"}</span>`;
    postedBtn.addEventListener("click", () => {
      const next = st.status === "posted" ? "draft" : "posted";
      setDraftState(d.id, { status: next }, d);
      renderModal();
    });
    rightBtns.appendChild(postedBtn);

    actions.appendChild(rightBtns);
    sheet.appendChild(actions);

    // Collapsed context & receipts
    const receipts = Array.isArray(d.receipts) ? d.receipts : [];
    const ideaText = d.idea || d.angle || "";
    if (ideaText || receipts.length) {
      const det = document.createElement("details");
      det.className = "notes";
      const sum = document.createElement("summary");
      sum.innerHTML = SVG.chevron + `<span>Context &amp; receipts (${receipts.length})</span>`;
      det.appendChild(sum);

      const body = document.createElement("div");
      body.className = "notes-body";
      if (ideaText) {
        const p = document.createElement("p");
        p.className = "notes-idea";
        p.textContent = ideaText;
        body.appendChild(p);
      }
      if (d.target_metric) {
        const m = document.createElement("span");
        m.className = "notes-metric";
        m.textContent = "Goal: " + formatMetric(d.target_metric);
        body.appendChild(m);
      }
      if (receipts.length) {
        const ul = document.createElement("ul");
        for (const r of receipts) {
          const li = document.createElement("li");
          li.textContent = r;
          ul.appendChild(li);
        }
        body.appendChild(ul);
      }
      det.appendChild(body);
      sheet.appendChild(det);
    }
  }

  /* ---------------------------------------------------------------- Global Events */
  document.getElementById("platform-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-platform]");
    if (!btn) return;
    activePlatform = btn.dataset.platform;
    document.querySelectorAll("#platform-filters .seg-btn").forEach((p) =>
      p.classList.toggle("active", p === btn)
    );
    renderWall();
  });

  document.getElementById("editor-modal").addEventListener("click", (e) => {
    if (e.target.id === "editor-modal") closeModal();
  });

  document.getElementById("image-picker").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file || !pendingImageDraftId) return;
    const d = (DATA.drafts || []).find((x) => x.id === pendingImageDraftId);
    pendingImageDraftId = null;
    if (d) attachFileToDraft(d, file);
  });

  document.addEventListener("paste", (e) => {
    if (!editingId) return;
    const items = e.clipboardData && e.clipboardData.items;
    if (!items) return;
    for (const item of items) {
      if (item.type && item.type.startsWith("image/")) {
        const file = item.getAsFile();
        const d = (DATA.drafts || []).find((x) => x.id === editingId);
        if (file && d) {
          e.preventDefault();
          attachFileToDraft(d, file);
          break;
        }
      }
    }
  });

  document.addEventListener("keydown", (e) => {
    if (!editingId) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeModal();
      return;
    }
    const tag = document.activeElement && document.activeElement.tagName;
    if (tag === "TEXTAREA" || tag === "INPUT") return;
    const visible = getVisibleDrafts();
    const idx = visible.findIndex((x) => x.id === editingId);
    if (e.key === "ArrowRight" && idx >= 0 && idx < visible.length - 1) {
      e.preventDefault();
      editingId = visible[idx + 1].id;
      renderModal();
    } else if (e.key === "ArrowLeft" && idx > 0) {
      e.preventDefault();
      editingId = visible[idx - 1].id;
      renderModal();
    }
  });

  window.addEventListener("resize", () => {
    const nextCols = getColumnCount();
    if (nextCols !== lastColCount) renderWall();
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
        idea: d.idea || null,
        target_metric: d.target_metric || null,
        status: curState.status,
        was_edited: orig !== finalText,
        edit_ratio: wordDiffRatio(orig, finalText),
        has_image: Boolean(curState.image),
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
    showToast("Exported review log");
  });

  renderWall();
})();
</script>
</body>
</html>
"""


def _file_to_data_uri(path: Path) -> str | None:
    if not path.is_file():
        return None
    mime, _ = mimetypes.guess_type(str(path))
    if not mime or not mime.startswith("image/"):
        return None
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _masthead_photo_html() -> str:
    asset_path = Path(__file__).resolve().parent.parent / "assets" / "masthead.jpg"
    uri = _file_to_data_uri(asset_path)
    if not uri:
        return ""
    return (
        '<div class="masthead-photo">'
        f'<img src="{uri}" width="760" height="301" '
        'alt="Open blank notebook with a wooden pencil on a desk" decoding="async" />'
        "</div>"
    )


def _prepare_payload(data: dict[str, Any]) -> dict[str, Any]:
    prepared = copy.deepcopy(data)
    for draft in prepared.get("drafts", []):
        if not isinstance(draft, dict):
            continue
        raw = draft.get("media_path") or draft.get("image") or ""
        if not isinstance(raw, str) or not raw.strip():
            continue
        val = raw.strip()
        if val.startswith(("http://", "https://", "data:")):
            draft["_embedded_image"] = val
            continue
        candidate = Path(os.path.expanduser(val))
        uri = _file_to_data_uri(candidate)
        if uri:
            draft["_embedded_image"] = uri
    return prepared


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
    prepared = _prepare_payload(data)
    payload = json.dumps(prepared, ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__MASTHEAD_PHOTO_HTML__", _masthead_photo_html())
    return html.replace("__WORTHSHARE_JSON__", payload)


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
    parser = argparse.ArgumentParser(description="Build self-contained HTML post wall for worthshare drafts.")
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
