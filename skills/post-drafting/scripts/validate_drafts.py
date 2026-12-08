#!/usr/bin/env python3
"""Validate worthshare post drafts JSON and optionally render the Markdown mirror.

Usage:
  python3 validate_drafts.py <drafts.json> [--context PATH] [--render-md PATH] [--strict] [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_PLATFORMS = {"x", "linkedin"}
ALLOWED_FORMATS = {
    "x": {"single", "thread"},
    "linkedin": {"post"},
}
ALLOWED_METRICS = {
    "reply_debate",
    "war_story_replies",
    "bookmark_save",
    "laugh_share",
    "product_curiosity",
}
ALLOWED_STATUSES = {"draft", "ready", "posted", "skipped"}

REQUIRED_DRAFT_KEYS = (
    "id",
    "platform",
    "format",
    "facture_id",
    "facture_title",
    "idea",
    "target_metric",
    "angle",
    "receipts",
    "content",
    "thread_posts",
    "media_idea",
    "privacy_note",
    "status",
)

LOCAL_PATH_RE = re.compile(
    r"(?:/Users/|/home/|~/?\.worthshare/|~/?\.claude/|~/?\.gemini/)"
)

CLICHE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("game changer", re.compile(r"\bgame[\s-]changer\b", re.IGNORECASE)),
    ("let that sink in", re.compile(r"\blet that sink in\b", re.IGNORECASE)),
    (
        "I spent X so you don't have to",
        re.compile(
            r"\bi spent \d+\+?\s*(?:hours?|days?|weeks?|months?)\s+so you don'?t have to\b",
            re.IGNORECASE,
        ),
    ),
    (
        "in today's fast-paced",
        re.compile(r"\bin today'?s fast-paced\b", re.IGNORECASE),
    ),
    (
        "rapidly evolving ecosystem",
        re.compile(r"\brapidly evolving (?:ai )?ecosystem\b", re.IGNORECASE),
    ),
    ("excited to share", re.compile(r"\bexcited to share\b", re.IGNORECASE)),
    (
        "thrilled to announce",
        re.compile(r"\bthrilled to announce\b", re.IGNORECASE),
    ),
    ("here are N lessons", re.compile(r"\bhere are \d+ lessons\b", re.IGNORECASE)),
    ("synergy across", re.compile(r"\bsynergy across\b", re.IGNORECASE)),
]

BANNED_EMOJI_RE = re.compile(r"[🧵👇🚀🔥💡✨🎯⚡🙌👏]")
GENERAL_EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\U00002702-\U000027B0]"
)
HASHTAG_BLOCK_RE = re.compile(r"(?:^|\s)(?:#[A-Za-z][A-Za-z0-9_]*\s*){2,}")
WE_PRONOUN_RE = re.compile(r"\b(?:we|we're|we've|we'd|we'll|our|ours|us)\b", re.IGNORECASE)
QUOTED_TEXT_RE = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'')
DESIGN_HOMEWORK_RE = re.compile(
    r"\b(?:clean timeline diagram|timeline diagram|create a diagram|make a chart|"
    r"design a|infographic|comparison chart|anonymized table|compact cost\s*(?:&|and)\s*accuracy table)\b",
    re.IGNORECASE,
)

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "had", "has", "have", "how", "i", "in", "into", "is", "it", "its", "my",
    "not", "of", "on", "or", "our", "out", "so", "that", "the", "their",
    "them", "then", "this", "to", "up", "vs", "was", "we", "were", "what",
    "when", "where", "which", "who", "why", "with", "you", "your",
}


def parse_context_rules(context_path: Path | None) -> dict[str, bool]:
    rules = {
        "solo_builder": False,
        "ban_em_dash": False,
        "ban_emojis": False,
        "ban_hashtags": True,
    }
    if not context_path or not context_path.exists():
        return rules

    text = context_path.read_text(encoding="utf-8", errors="replace")
    lower = text.lower()
    if re.search(r"\bsolo\s+(?:builder|founder|dev|developer|indie)\b", lower):
        rules["solo_builder"] = True
    if re.search(r"no\s+em[-\s]?dash", lower) or "em-dash spam" in lower:
        rules["ban_em_dash"] = True
    if re.search(r"no\s+emojis?\b", lower):
        rules["ban_emojis"] = True
    if re.search(r"no\s+hashtag", lower):
        rules["ban_hashtags"] = True
    return rules


def content_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in STOP_WORDS}


def jaccard_similarity(a: str, b: str) -> float:
    ta = content_tokens(a)
    tb = content_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def linkedin_fold_length(content: str) -> int:
    """Measure the length of the opening 2 non-empty lines (above the ~210-char fold)."""
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return 0
    if len(lines) == 1:
        return len(lines[0])
    return len(lines[0]) + 1 + len(lines[1])


def strip_quoted_spans(text: str) -> str:
    return QUOTED_TEXT_RE.sub(" ", text)


def validate_batch(
    data: Any,
    context_rules: dict[str, bool] | None = None,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    rules = context_rules or {
        "solo_builder": False,
        "ban_em_dash": False,
        "ban_emojis": False,
        "ban_hashtags": True,
    }

    if not isinstance(data, dict):
        return ["Top-level JSON must be an object."], warnings

    for key in ("generated_at", "facture_file"):
        val = data.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"Top-level '{key}' must be a non-empty string.")

    trends_file = data.get("trends_file")
    if "trends_file" in data and trends_file is not None and not isinstance(trends_file, str):
        errors.append("Top-level 'trends_file' must be a string or null.")

    skipped = data.get("skipped_candidates")
    if skipped is not None:
        if not isinstance(skipped, list):
            errors.append("Top-level 'skipped_candidates' must be a list when provided.")
        else:
            for idx, item in enumerate(skipped):
                if not isinstance(item, dict) or not str(item.get("facture_id", "")).strip() or not str(item.get("reason", "")).strip():
                    errors.append(
                        f"skipped_candidates[{idx}] must have non-empty 'facture_id' and 'reason'."
                    )

    drafts = data.get("drafts")
    if not isinstance(drafts, list):
        errors.append("Top-level 'drafts' must be a list.")
        return errors, warnings

    seen_ids: set[str] = set()
    seen_story_platform_metric: set[tuple[str, str, str]] = set()

    for idx, d in enumerate(drafts):
        label = f"drafts[{idx}]"
        if not isinstance(d, dict):
            errors.append(f"{label}: draft entry must be an object.")
            continue

        draft_id = str(d.get("id") or f"#{idx + 1}")
        label = f"{draft_id}"

        for req in REQUIRED_DRAFT_KEYS:
            if req not in d:
                errors.append(f"{label}: missing required field '{req}'.")

        if isinstance(d.get("id"), str) and d["id"].strip():
            if d["id"] in seen_ids:
                errors.append(f"{label}: duplicate draft id '{d['id']}'.")
            seen_ids.add(d["id"])
        else:
            errors.append(f"{label}: 'id' must be a non-empty string.")

        platform = d.get("platform")
        fmt = d.get("format")
        if platform not in ALLOWED_PLATFORMS:
            errors.append(f"{label}: invalid platform '{platform}' (expected x or linkedin).")
        elif fmt not in ALLOWED_FORMATS[platform]:
            errors.append(
                f"{label}: invalid format '{fmt}' for platform '{platform}' "
                f"(expected {sorted(ALLOWED_FORMATS[platform])})."
            )

        for str_key in ("facture_id", "facture_title", "angle", "privacy_note"):
            val = d.get(str_key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{label}: '{str_key}' must be a non-empty string.")

        idea = d.get("idea")
        if not isinstance(idea, str) or len(idea.strip()) < 15:
            errors.append(f"{label}: 'idea' must be a clear sentence (>= 15 chars).")
        elif isinstance(d.get("facture_title"), str):
            sim = jaccard_similarity(idea, d["facture_title"])
            if sim >= 0.70:
                warnings.append(
                    f"{label}: 'idea' closely mirrors 'facture_title' (overlap {sim:.0%}) - "
                    "check that it states a transferable idea rather than summarizing the card."
                )

        metric = d.get("target_metric")
        if metric not in ALLOWED_METRICS:
            errors.append(
                f"{label}: invalid target_metric '{metric}' "
                f"(expected one of {sorted(ALLOWED_METRICS)})."
            )

        status = d.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"{label}: invalid status '{status}'.")

        receipts = d.get("receipts")
        if not isinstance(receipts, list) or not receipts or not all(isinstance(r, str) and r.strip() for r in receipts):
            errors.append(f"{label}: 'receipts' must be a non-empty list of strings.")

        media_idea = d.get("media_idea")
        if not isinstance(media_idea, str):
            errors.append(f"{label}: 'media_idea' must be a string (use '' if none).")
        else:
            if LOCAL_PATH_RE.search(media_idea):
                errors.append(f"{label}: 'media_idea' leaks a local filesystem path.")
            if DESIGN_HOMEWORK_RE.search(media_idea):
                warnings.append(
                    f"{label}: 'media_idea' suggests design homework ('{media_idea[:70]}...') - "
                    "prefer a real screenshot/artifact on disk or leave empty."
                )

        privacy_note = d.get("privacy_note")
        if isinstance(privacy_note, str) and privacy_note.strip():
            if privacy_note != "Public-safe" and not privacy_note.startswith("[CHECK PRIVACY]"):
                warnings.append(
                    f"{label}: privacy_note '{privacy_note}' is neither exact 'Public-safe' "
                    "nor '[CHECK PRIVACY] ...' (post-studio shows an orange warning badge for anything other than 'Public-safe')."
                )

        if isinstance(d.get("facture_id"), str) and platform in ALLOWED_PLATFORMS and metric in ALLOWED_METRICS:
            combo = (d["facture_id"], platform, metric)
            if combo in seen_story_platform_metric:
                warnings.append(
                    f"{label}: duplicate (facture_id={d['facture_id']}, platform={platform}, target_metric={metric}) - "
                    "only write two drafts for the same story/platform if they target different metrics."
                )
            seen_story_platform_metric.add(combo)

        content = d.get("content")
        thread_posts = d.get("thread_posts")
        if not isinstance(content, str) or not content.strip():
            errors.append(f"{label}: 'content' must be a non-empty string.")
            continue
        if not isinstance(thread_posts, list) or not all(isinstance(p, str) for p in thread_posts):
            errors.append(f"{label}: 'thread_posts' must be a list of strings.")
            continue

        texts_to_check: list[tuple[str, str]] = []
        if platform == "x" and fmt == "single":
            if thread_posts:
                errors.append(f"{label}: X single post must have empty 'thread_posts'.")
            if len(content) > 280:
                errors.append(f"{label}: X single post is {len(content)} chars (limit 280).")
            elif len(content) > 250:
                warnings.append(
                    f"{label}: X single post is {len(content)} chars (>250) - check if cutting secondary receipts makes it hit harder."
                )
            texts_to_check.append((label, content))
        elif platform == "x" and fmt == "thread":
            if not (2 <= len(thread_posts) <= 4):
                errors.append(f"{label}: X thread must have 2-4 'thread_posts' (found {len(thread_posts)}).")
            expected_joined = "\n\n---\n\n".join(thread_posts)
            if content != expected_joined:
                errors.append(
                    f"{label}: X thread 'content' must equal 'thread_posts' joined by '\\n\\n---\\n\\n'."
                )
            for p_idx, post in enumerate(thread_posts, start=1):
                p_label = f"{label}[{p_idx}/{len(thread_posts)}]"
                if not post.strip():
                    errors.append(f"{p_label}: thread post is empty.")
                elif len(post) > 280:
                    errors.append(f"{p_label}: thread post is {len(post)} chars (limit 280).")
                elif len(post) > 250:
                    warnings.append(
                        f"{p_label}: thread post is {len(post)} chars (>250) - tight for X."
                    )
                texts_to_check.append((p_label, post))
        elif platform == "linkedin":
            if thread_posts:
                errors.append(f"{label}: LinkedIn post must have empty 'thread_posts'.")
            if len(content) > 3000:
                errors.append(f"{label}: LinkedIn post is {len(content)} chars (limit 3000).")
            elif len(content) < 450:
                warnings.append(f"{label}: LinkedIn post is short ({len(content)} chars; typical sweet spot 650-1300).")
            elif len(content) > 1500:
                warnings.append(f"{label}: LinkedIn post is long ({len(content)} chars; typical sweet spot 650-1300).")
            fold_len = linkedin_fold_length(content)
            if fold_len > 210:
                warnings.append(
                    f"{label}: LinkedIn opening 2 lines are {fold_len} chars (>210-char 'See more' fold)."
                )
            texts_to_check.append((label, content))

        for t_label, text in texts_to_check:
            if LOCAL_PATH_RE.search(text):
                errors.append(f"{t_label}: leaks a local filesystem path in post copy.")
            for name, pat in CLICHE_PATTERNS:
                if pat.search(text):
                    errors.append(f"{t_label}: contains banned cliché '{name}'.")
            if BANNED_EMOJI_RE.search(text):
                errors.append(f"{t_label}: contains banned emoji.")
            elif rules["ban_emojis"] and GENERAL_EMOJI_RE.search(text):
                errors.append(f"{t_label}: contains emoji (banned by context.md).")
            if rules["ban_hashtags"] and HASHTAG_BLOCK_RE.search(text):
                errors.append(f"{t_label}: contains hashtag block.")
            em_count = text.count("—")
            if em_count > 0:
                if rules["ban_em_dash"] or em_count > 1:
                    errors.append(f"{t_label}: contains em-dash '—' ({em_count}x).")
                else:
                    warnings.append(f"{t_label}: contains em-dash '—' (prefer spaced hyphen or short sentences).")
            if rules["solo_builder"]:
                unquoted = strip_quoted_spans(text)
                if WE_PRONOUN_RE.search(unquoted):
                    warnings.append(
                        f"{t_label}: uses 'we/our/us' despite solo-builder context.md - use 'I/my' for voice consistency."
                    )

    return errors, warnings


def render_markdown(data: dict[str, Any]) -> str:
    generated_at = str(data.get("generated_at", ""))
    date_part = generated_at[:10] if len(generated_at) >= 10 else "drafts"
    lines: list[str] = [
        f"# Post Drafts - {date_part}",
        "",
        f"- **Generated at:** `{generated_at}`",
        f"- **Facture file:** `{data.get('facture_file', '')}`",
        f"- **Trends file:** `{data.get('trends_file') or 'none'}`",
        "",
        "---",
        "",
    ]

    drafts = data.get("drafts") or []
    if not drafts:
        lines.append("_No drafts met the bar in this batch._")
        lines.append("")
    else:
        for d in drafts:
            plat = "LinkedIn" if d.get("platform") == "linkedin" else "X"
            fmt = d.get("format", "")
            if fmt == "thread":
                fmt_label = f"thread, {len(d.get('thread_posts') or [])} posts"
            else:
                fmt_label = fmt
            lines.append(f"## {d.get('id')} - {plat} (`{fmt_label}`) | Source: `{d.get('facture_id')}`")
            lines.append(f"**Idea:** {d.get('idea', '')}  ")
            lines.append(f"**Target metric:** `{d.get('target_metric', '')}`  ")
            lines.append(f"**Angle:** {d.get('angle', '')}  ")
            lines.append(f"**Privacy:** {d.get('privacy_note', '')}")
            lines.append("")

            if fmt == "thread" and d.get("thread_posts"):
                posts = d["thread_posts"]
                for i, post in enumerate(posts, start=1):
                    lines.append(f"**{i}/{len(posts)}** ({len(post)} chars)")
                    for ln in post.splitlines():
                        lines.append(f"> {ln}" if ln else ">")
                    lines.append("")
            else:
                body = str(d.get("content", ""))
                for ln in body.splitlines():
                    lines.append(f"> {ln}" if ln else ">")
                lines.append("")

            receipts = d.get("receipts") or []
            if receipts:
                lines.append("- **Receipts kept:**")
                for r in receipts:
                    lines.append(f"  - {r}")
            media = str(d.get("media_idea") or "").strip()
            if media:
                lines.append(f"- **Media:** {media}")
            lines.append("")
            lines.append("---")
            lines.append("")

    skipped = data.get("skipped_candidates") or []
    if skipped:
        lines.append("## Skipped Candidates")
        lines.append("")
        for item in skipped:
            lines.append(f"- **{item.get('facture_id')}**: {item.get('reason')}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate worthshare post drafts JSON and optionally render the Markdown mirror."
    )
    parser.add_argument("drafts_json", help="Path to drafts JSON file.")
    parser.add_argument(
        "--context",
        help="Optional path to creator context.md for solo-builder and voice ban checks.",
    )
    parser.add_argument(
        "--render-md",
        help="Optional path to write the rendered Markdown mirror when validation passes.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures (non-zero exit).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit validation report as JSON.",
    )
    args = parser.parse_args(argv)

    in_path = Path(os.path.expanduser(args.drafts_json))
    if not in_path.exists():
        print(f"Error: file not found: {in_path}", file=sys.stderr)
        return 1

    try:
        data = json.loads(in_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON in {in_path}: {exc}", file=sys.stderr)
        return 1

    ctx_path = Path(os.path.expanduser(args.context)) if args.context else None
    rules = parse_context_rules(ctx_path)
    errors, warnings = validate_batch(data, rules)

    failed = bool(errors) or (args.strict and bool(warnings))

    rendered_path: str | None = None
    if args.render_md and not errors:
        md_path = Path(os.path.expanduser(args.render_md))
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_markdown(data), encoding="utf-8")
        rendered_path = str(md_path)

    if args.as_json:
        print(
            json.dumps(
                {
                    "ok": not failed,
                    "draft_count": len(data.get("drafts", [])) if isinstance(data, dict) and isinstance(data.get("drafts"), list) else 0,
                    "errors": errors,
                    "warnings": warnings,
                    "rendered_md": rendered_path,
                },
                indent=2,
            )
        )
    else:
        count = len(data.get("drafts", [])) if isinstance(data, dict) and isinstance(data.get("drafts"), list) else 0
        status_word = "FAIL" if failed else "OK"
        print(f"[{status_word}] {in_path.name}: {count} drafts, {len(errors)} error(s), {len(warnings)} warning(s)")
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN:  {w}")
        if rendered_path:
            print(f"  Rendered Markdown: {rendered_path}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
