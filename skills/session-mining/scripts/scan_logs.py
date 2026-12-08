#!/usr/bin/env python3
"""Zero-dependency session log scanner for Claude Code, Antigravity, and Codex.

Subcommands:
  list   [--days 7] [--agent all|claude|antigravity|codex] [--project STR]
         [--limit 30] [--min-turns 2]
  digest <session_path> [--max-chars 14000]
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

HOME = str(Path.home())

SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"-----BEGIN [A-Z0-9 ]+PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]+PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\b(sk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{16,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\b(AIza[0-9A-Za-z_-]{20,})\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\b(xox[baprs]-[0-9A-Za-z-]{10,})\b"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(AKIA[0-9A-Z]{16})\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]{16,}"), r"\1[REDACTED_TOKEN]"),
    (
        re.compile(r"(?i)\b([A-Z0-9_]*(?:API_KEY|SECRET|TOKEN|PASSWORD|PASSWD|PRIVATE_KEY)[A-Z0-9_]*\s*[=:]\s*)['\"]?[^\s'\";]{8,}['\"]?"),
        r"\1[REDACTED]",
    ),
]


def scrub_text(text: str) -> str:
    if not text:
        return ""
    out = text.replace(HOME, "~")
    out = re.sub(r"/(?:Users|home)/[^/\s\"']+", "~", out)
    for pattern, repl in SECRET_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def clean_prompt_wrappers(text: str) -> str:
    """Strip noisy agent XML wrappers while preserving actual user text."""
    if not text:
        return ""
    # Extract inner <USER_REQUEST> if present (Antigravity format)
    m = re.search(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", text)
    if m:
        text = m.group(1)
    # Remove noisy metadata/system blocks
    for tag in (
        "ADDITIONAL_METADATA",
        "USER_SETTINGS_CHANGE",
        "system-reminder",
        "environment_context",
        "local-command-caveat",
    ):
        text = re.sub(rf"<{tag}>[\s\S]*?</{tag}>", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def infer_project_from_claude_dir(dir_name: str) -> str:
    # e.g. -Users-alice-projects-worthshare -> worthshare
    parts = [p for p in dir_name.strip("-").split("-") if p]
    for marker in ("projects", "repos", "code", "workspace", "workspaces", "src", "dev"):
        if marker in parts:
            idx = parts.index(marker)
            rest = parts[idx + 1 :]
            if rest:
                return "-".join(rest)
    if len(parts) >= 2 and parts[0] in ("Users", "home"):
        rest = parts[2:]
        return "-".join(rest) if rest else "~"
    return dir_name


def extract_text_from_content(content: Any) -> tuple[str, list[str]]:
    """Extract plain text and tool names from Claude/Codex message content."""
    if isinstance(content, str):
        return content, []
    texts: list[str] = []
    tools: list[str] = []
    if isinstance(content, list):
        for item in content:
            if isinstance(item, str):
                texts.append(item)
            elif isinstance(item, dict):
                itype = item.get("type", "")
                if itype in ("text", "input_text", "output_text") and isinstance(item.get("text"), str):
                    texts.append(item["text"])
                elif itype == "tool_use" and item.get("name"):
                    tools.append(str(item["name"]))
    return "\n".join(t for t in texts if t).strip(), tools


def detect_agent(path: Path) -> str:
    s = str(path)
    if "/.claude/projects/" in s:
        return "claude"
    if "/.gemini/antigravity" in s:
        return "antigravity"
    if "/.codex/sessions/" in s:
        return "codex"
    return "unknown"


def parse_session(path: Path) -> dict[str, Any]:
    agent = detect_agent(path)
    turns: list[dict[str, Any]] = []
    title = ""
    project = ""
    cost_usd: float | None = None
    lines_added: int | None = None
    lines_removed: int | None = None
    models: set[str] = set()

    if agent == "claude":
        project = infer_project_from_claude_dir(path.parent.name)
    elif agent == "antigravity":
        project = "antigravity"

    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if agent == "claude":
                    if obj.get("isSidechain"):
                        continue
                    otype = obj.get("type")
                    if otype == "ai-title" and obj.get("aiTitle"):
                        title = str(obj["aiTitle"])
                    elif otype == "cost-state":
                        if isinstance(obj.get("totalCostUSD"), (int, float)):
                            cost_usd = round(float(obj["totalCostUSD"]), 4)
                        if isinstance(obj.get("totalLinesAdded"), int):
                            lines_added = obj["totalLinesAdded"]
                        if isinstance(obj.get("totalLinesRemoved"), int):
                            lines_removed = obj["totalLinesRemoved"]
                    elif otype in ("user", "assistant"):
                        if obj.get("isMeta"):
                            continue
                        msg = obj.get("message") or {}
                        if isinstance(msg.get("model"), str):
                            models.add(msg["model"])
                        text, tools = extract_text_from_content(msg.get("content"))
                        text = clean_prompt_wrappers(text)
                        if text or tools:
                            turns.append(
                                {
                                    "role": otype,
                                    "text": text,
                                    "tools": tools,
                                    "ts": obj.get("timestamp", ""),
                                }
                            )

                elif agent == "antigravity":
                    otype = obj.get("type")
                    if otype == "USER_INPUT":
                        text = clean_prompt_wrappers(str(obj.get("content") or ""))
                        if text:
                            turns.append(
                                {
                                    "role": "user",
                                    "text": text,
                                    "tools": [],
                                    "ts": obj.get("created_at", ""),
                                }
                            )
                    elif otype == "PLANNER_RESPONSE":
                        if isinstance(obj.get("model"), str):
                            models.add(obj["model"])
                        text = str(obj.get("content") or "").strip()
                        raw_calls = obj.get("tool_calls") or []
                        tools = [
                            str(c.get("name"))
                            for c in raw_calls
                            if isinstance(c, dict) and c.get("name")
                        ]
                        if text or tools:
                            turns.append(
                                {
                                    "role": "assistant",
                                    "text": text,
                                    "tools": tools,
                                    "ts": obj.get("created_at", ""),
                                }
                            )

                elif agent == "codex":
                    otype = obj.get("type")
                    payload = obj.get("payload") or {}
                    if otype == "session_meta" and isinstance(payload, dict):
                        cwd = payload.get("cwd")
                        if isinstance(cwd, str) and cwd:
                            project = Path(cwd).name or cwd
                    elif otype == "response_item" and isinstance(payload, dict):
                        ptype = payload.get("type")
                        role = payload.get("role")
                        if ptype == "message" and role in ("user", "assistant"):
                            text, tools = extract_text_from_content(payload.get("content"))
                            text = clean_prompt_wrappers(text)
                            # Skip injected AGENTS.md / skill boilerplate blocks
                            if text.startswith("# AGENTS.md") or "<INSTRUCTIONS>" in text[:120]:
                                continue
                            if text or tools:
                                turns.append(
                                    {
                                        "role": role,
                                        "text": text,
                                        "tools": tools,
                                        "ts": obj.get("timestamp", ""),
                                    }
                                )
                        elif ptype in ("custom_tool_call", "function_call") and payload.get("name"):
                            turns.append(
                                {
                                    "role": "assistant",
                                    "text": "",
                                    "tools": [str(payload["name"])],
                                    "ts": obj.get("timestamp", ""),
                                }
                            )
    except OSError as exc:
        return {"error": str(exc), "path": str(path)}

    # Merge consecutive assistant tool-only entries to keep digest tight
    merged: list[dict[str, Any]] = []
    for t in turns:
        if (
            merged
            and merged[-1]["role"] == "assistant"
            and t["role"] == "assistant"
            and not merged[-1]["text"]
            and not t["text"]
        ):
            merged[-1]["tools"].extend(t["tools"])
        else:
            merged.append(t)

    user_turns = [t for t in merged if t["role"] == "user" and t["text"]]
    assistant_turns = [t for t in merged if t["role"] == "assistant" and t["text"]]

    preview = ""
    if user_turns:
        preview = re.sub(r"\s+", " ", scrub_text(user_turns[0]["text"]))[:180]

    # Try to infer Antigravity project name from first workspace path if mentioned
    if agent == "antigravity" and project == "antigravity":
        for t in merged[:10]:
            m = re.search(r"/(?:projects|repos|code|workspace|dev)/([A-Za-z0-9._-]+)", t["text"])
            if m:
                project = m.group(1)
                break

    stat = path.stat()
    mtime = dt.datetime.fromtimestamp(stat.st_mtime, tz=dt.timezone.utc).isoformat()
    sid = path.parent.parent.parent.name if agent == "antigravity" else path.stem

    return {
        "id": sid,
        "agent": agent,
        "project": scrub_text(project or "unknown"),
        "title": scrub_text(title),
        "modified_at": mtime,
        "size_kb": round(stat.st_size / 1024, 1),
        "user_turns": len(user_turns),
        "assistant_turns": len(assistant_turns),
        "cost_usd": cost_usd,
        "lines_added": lines_added,
        "lines_removed": lines_removed,
        "models": sorted(models),
        "preview": preview,
        "path": str(path),
        "turns": merged,
    }


def discover_files(agent_filter: str, cutoff_ts: float) -> list[Path]:
    patterns: list[tuple[str, str]] = []
    if agent_filter in ("all", "claude"):
        patterns.append(("claude", os.path.expanduser("~/.claude/projects/*/*.jsonl")))
    if agent_filter in ("all", "antigravity"):
        patterns.append(("antigravity", os.path.expanduser("~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl")))
        patterns.append(("antigravity", os.path.expanduser("~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl")))
    if agent_filter in ("all", "codex"):
        patterns.append(("codex", os.path.expanduser("~/.codex/sessions/**/*.jsonl")))

    found: list[tuple[float, Path]] = []
    for _, pat in patterns:
        for match in glob.glob(pat, recursive=True):
            p = Path(match)
            try:
                mtime = p.stat().st_mtime
            except OSError:
                continue
            if mtime >= cutoff_ts:
                found.append((mtime, p))

    found.sort(key=lambda pair: pair[0], reverse=True)
    return [p for _, p in found]


def cmd_list(args: argparse.Namespace) -> int:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    files = discover_files(args.agent, cutoff.timestamp())
    proj_filter = (args.project or "").lower().strip()

    results: list[dict[str, Any]] = []
    for f in files:
        if len(results) >= args.limit:
            break
        info = parse_session(f)
        if "error" in info:
            continue
        if info["user_turns"] < args.min_turns:
            continue
        if proj_filter and proj_filter not in info["project"].lower() and proj_filter not in info["preview"].lower():
            continue
        info.pop("turns", None)
        results.append(info)

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


def format_turn(t: dict[str, Any], max_turn_chars: int = 1200) -> str:
    role = t["role"].upper()
    text = scrub_text(t["text"])
    tools = t.get("tools") or []
    parts: list[str] = []
    if text:
        if len(text) > max_turn_chars:
            head = int(max_turn_chars * 0.65)
            tail = max_turn_chars - head
            text = f"{text[:head]}\n...[truncated]...\n{text[-tail:]}"
        parts.append(text)
    if tools:
        # Compact tool summary with counts
        counts: dict[str, int] = {}
        for name in tools:
            counts[name] = counts.get(name, 0) + 1
        tool_str = ", ".join(f"{k}×{v}" if v > 1 else k for k, v in counts.items())
        parts.append(f"[tools: {tool_str}]")
    body = "\n".join(parts).strip()
    return f"### {role}\n{body}\n" if body else ""


def cmd_digest(args: argparse.Namespace) -> int:
    path = Path(os.path.expanduser(args.session_path))
    if not path.exists():
        print(f"Error: session file not found: {path}", file=sys.stderr)
        return 1

    info = parse_session(path)
    if "error" in info:
        print(f"Error parsing session: {info['error']}", file=sys.stderr)
        return 1

    header_lines = [
        f"# Session Digest ({info['agent']})",
        f"- **Session ID:** `{info['id']}`",
        f"- **Project:** `{info['project']}`",
        f"- **Modified:** {info['modified_at']}",
        f"- **Turns:** {info['user_turns']} user / {info['assistant_turns']} assistant",
    ]
    if info.get("title"):
        header_lines.append(f"- **Title:** {info['title']}")
    if info.get("models"):
        header_lines.append(f"- **Models:** {', '.join(info['models'])}")
    if info.get("cost_usd") is not None:
        stats = f"${info['cost_usd']:.2f}"
        if info.get("lines_added") is not None:
            stats += f" (+{info['lines_added']}/-{info.get('lines_removed', 0)} lines)"
        header_lines.append(f"- **Stats:** {stats}")
    header_lines.append(f"- **Path:** `{scrub_text(info['path'])}`")
    header = "\n".join(header_lines) + "\n\n---\n\n"

    formatted = [format_turn(t) for t in info["turns"]]
    formatted = [b for b in formatted if b]

    budget = max(2000, args.max_chars - len(header))
    full_body = "\n".join(formatted)
    if len(full_body) <= budget:
        print(header + full_body)
        return 0

    # Keep opening + closing turns so we preserve both the problem and the outcome.
    head_budget = int(budget * 0.45)
    tail_budget = budget - head_budget - 80

    head_blocks: list[str] = []
    used = 0
    head_end_idx = 0
    for idx, blk in enumerate(formatted):
        if used + len(blk) > head_budget and head_blocks:
            break
        head_blocks.append(blk)
        used += len(blk) + 1
        head_end_idx = idx + 1

    tail_blocks: list[str] = []
    used_tail = 0
    for idx in range(len(formatted) - 1, head_end_idx - 1, -1):
        blk = formatted[idx]
        if used_tail + len(blk) > tail_budget and tail_blocks:
            break
        tail_blocks.append(blk)
        used_tail += len(blk) + 1
    tail_blocks.reverse()

    omitted = max(0, len(formatted) - len(head_blocks) - len(tail_blocks))
    middle_note = f"\n\n> ... [{omitted} middle turns omitted to fit {args.max_chars} char budget] ...\n\n"
    print(header + "\n".join(head_blocks) + middle_note + "\n".join(tail_blocks))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scan local coding-agent logs for worthshare.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List recent coding-agent sessions as compact JSON.")
    p_list.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7).")
    p_list.add_argument("--agent", choices=["all", "claude", "antigravity", "codex"], default="all")
    p_list.add_argument("--project", type=str, default="", help="Filter by project substring.")
    p_list.add_argument("--limit", type=int, default=30, help="Max sessions to list (default: 30).")
    p_list.add_argument("--min-turns", type=int, default=2, help="Min user turns (default: 2).")
    p_list.set_defaults(func=cmd_list)

    p_dig = sub.add_parser("digest", help="Produce a scrubbed, compact digest of one session.")
    p_dig.add_argument("session_path", help="Path to a session JSONL file.")
    p_dig.add_argument("--max-chars", type=int, default=14000, help="Max output characters (default: 14000).")
    p_dig.set_defaults(func=cmd_digest)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
