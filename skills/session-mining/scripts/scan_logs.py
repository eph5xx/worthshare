#!/usr/bin/env python3
"""Zero-dependency evidence-first session log scanner for Claude Code, Antigravity, and Codex.

Subcommands:
  list     [--days 7] [--agent all|claude|antigravity|codex] [--project STR]
           [--limit 50] [--min-turns 2] [--sort signal|recent] [--include-meta]
  evidence <session_path> [--max-chars 16000]
  digest   <session_path> [--max-chars 16000]   (alias for evidence)
  turn     <session_path> <turn_spec> [--max-chars 12000]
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

WORTHSHARE_META_COMMANDS = (
    "/session-mining",
    "/social-trends",
    "/creator-context",
    "/post-drafting",
    "/post-studio",
)

EDIT_TOOLS = {
    "Edit",
    "Write",
    "MultiEdit",
    "NotebookEdit",
    "edit_file",
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "apply_patch",
}

BASH_TOOLS = {"Bash", "run_command", "shell", "exec_command"}

READ_TOOLS = {
    "Read",
    "Glob",
    "Grep",
    "LS",
    "read_file",
    "find_by_name",
    "grep_search",
    "list_dir",
    "view_file",
}

PR_URL_RE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/\d+")
EXIT_CODE_RE = re.compile(r"Command exited with code (\d+)")
PROJECT_PATH_RE = re.compile(r"/(?:projects|repos|code|workspace|workspaces|src|dev)/([A-Za-z0-9._-]+)")
IGNORED_PROJECT_NAMES = {"null", "undefined", "none", "tmp", "temp", "var", "etc", "private", "dev"}
DOMAIN_SUFFIXES = ("-dev", "-com", "-io", "-ai", "-app", "-surf", "-org", "-net", "-co")

NOISY_TOOL_NAMES = {"ToolSearch", "TaskOutput", "TaskStop", "EnterPlanMode", "ExitPlanMode", "TodoWrite", "update_steps"}
CLASSIFIER_NOISE_MARKERS = (
    "server-side auto mode classifier gave no verdict",
    "Permission denied by user",
    "The user doesn't want to proceed with this tool use",
)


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
    m = re.search(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", text)
    if m:
        text = m.group(1)
    for tag in (
        "ADDITIONAL_METADATA",
        "USER_SETTINGS_CHANGE",
        "system-reminder",
        "environment_context",
        "local-command-caveat",
        "task-notification",
        "local-command-stdout",
        "local-command-stderr",
    ):
        text = re.sub(rf"<{tag}>[\s\S]*?</{tag}>", "", text)
    # Strip <pasted_content id="..."> wrapper tags while keeping the human text inside
    text = re.sub(r"</?pasted_content[^>]*>", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_project_from_text(text: str) -> str | None:
    for m in PROJECT_PATH_RE.finditer(text or ""):
        cand = m.group(1)
        if cand.lower() not in IGNORED_PROJECT_NAMES and len(cand) >= 2:
            return cand
    return None


def infer_project_from_claude_dir(dir_name: str) -> str:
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


def normalize_project(raw_project: str, projects_root: Path | None = None) -> str:
    """Collapse git worktree suffixes (repo-2 -> repo) and dot-encoded domain names (ephx-dev -> ephx.dev)."""
    name = (raw_project or "").strip()
    if not name or name in ("unknown", "antigravity", "~"):
        return name or "unknown"

    # Strip trailing worktree number (e.g. biviu-2, biviu-3 -> biviu), preserving pure numeric or versioned names
    m = re.match(r"^([A-Za-z][A-Za-z0-9._-]{1,})-(\d{1,2})$", name)
    if m:
        name = m.group(1)

    # Check if hyphen-encoded domain directory exists as dot-separated repo (e.g. ephx-dev -> ephx.dev)
    root = projects_root if projects_root is not None else Path(HOME) / "projects"
    for suffix in DOMAIN_SUFFIXES:
        if name.endswith(suffix):
            candidate = name[: -len(suffix)] + "." + suffix[1:]
            if (root / candidate).exists():
                name = candidate
                break

    return name


def detect_agent(path: Path) -> str:
    s = str(path)
    if "/.claude/projects/" in s:
        return "claude"
    if "/.gemini/antigravity" in s:
        return "antigravity"
    if "/.codex/sessions/" in s:
        return "codex"
    return "unknown"


def classify_tool(name: str) -> str:
    if name in BASH_TOOLS:
        return "bash"
    if name in EDIT_TOOLS:
        return "edits"
    if name in READ_TOOLS:
        return "reads"
    low = name.lower()
    if any(k in low for k in ("mcp__", "web", "search", "fetch", "browser", "treg", "http", "posthog", "serp", "seo")):
        return "external"
    return "other"


def summarize_tool_input(name: str, args: Any) -> tuple[str, list[str]]:
    """Return a concise scrubbed summary of tool args and any touched file paths."""
    touched: list[str] = []
    if not isinstance(args, dict):
        return (scrub_text(str(args))[:140] if args else ""), touched

    def _clean_val(v: Any) -> str:
        s = str(v).strip()
        if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
            s = s[1:-1]
        return scrub_text(s)

    for key in ("file_path", "Path", "TargetFile", "path", "notebook_path"):
        if args.get(key):
            p = _clean_val(args[key])
            if p:
                touched.append(p)

    if name in BASH_TOOLS:
        cmd = _clean_val(args.get("command") or args.get("CommandLine") or args.get("cmd") or "")
        cmd = re.sub(r"\s+", " ", cmd)
        return cmd[:180], touched

    if name in EDIT_TOOLS:
        target = touched[0] if touched else ""
        return target[:160], touched

    if name in READ_TOOLS:
        target = touched[0] if touched else _clean_val(args.get("pattern") or args.get("Query") or "")
        return target[:140], touched

    # External / MCP / search tools: keep compact key=value preview
    parts: list[str] = []
    for k in ("query", "url", "Query", "Url", "tool", "action", "CommandLine", "prompt"):
        if args.get(k):
            parts.append(f"{k}={_clean_val(args[k])[:100]}")
    if not parts:
        for k, v in list(args.items())[:3]:
            parts.append(f"{k}={_clean_val(v)[:80]}")
    return ", ".join(parts)[:180], touched


def extract_tool_result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for it in content:
            if isinstance(it, str):
                parts.append(it)
            elif isinstance(it, dict):
                if isinstance(it.get("text"), str):
                    parts.append(it["text"])
                elif it.get("type") == "image":
                    parts.append("[image]")
        return "\n".join(parts)
    if isinstance(content, dict):
        return json.dumps(content, ensure_ascii=False)
    return str(content or "")


def parse_ag_generic_output(content: str) -> tuple[str, bool]:
    """Strip Antigravity timing header and detect non-zero exit status."""
    text = content or ""
    is_error = False
    m = EXIT_CODE_RE.search(text)
    if m and int(m.group(1)) != 0:
        is_error = True
    # Strip Created At / Completed At boilerplate lines
    lines = [
        ln
        for ln in text.splitlines()
        if not ln.startswith("Created At:") and not ln.startswith("Completed At:")
    ]
    cleaned = "\n".join(lines).strip()
    if not is_error and any(tok in cleaned[:400] for tok in ("Traceback (most recent call last)", "Error:", "FAILED", "SyntaxError:")):
        is_error = True
    return cleaned, is_error


def is_meta_session(user_texts: list[str], title: str) -> bool:
    if not user_texts:
        return True
    first = user_texts[0].strip()
    low_first = first.lower()
    for cmd in WORTHSHARE_META_COMMANDS:
        if low_first.startswith(cmd) or f"<command-name>{cmd}</command-name>" in low_first:
            return True
    if low_first.startswith("<command-message>"):
        for cmd in WORTHSHARE_META_COMMANDS:
            if cmd.lstrip("/") in low_first[:120]:
                return True
    return False


def is_boilerplate_user_text(text: str) -> bool:
    t = text.strip()
    if not t:
        return True
    if t.startswith("<command-name>") or t.startswith("<command-message>") or t.startswith("<artifact-content-authored-by-others"):
        return True
    if t.lower() in ("claude", "hi", "hello", "continue", "ok", "yes", "no"):
        return True
    if t in ("[Request interrupted by user]", "[Request interrupted by user for tool use]"):
        return True
    if t.startswith("This session is being continued from a previous conversation"):
        return True
    if t.startswith("Base directory for this skill:"):
        return True
    return False


def compact_snippet(text: str, max_len: int = 150) -> str:
    s = re.sub(r"\s+", " ", scrub_text(text)).strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


def build_user_arc(user_texts: list[str]) -> list[str]:
    """Pick 1-2 short user snippets (opening + best middle/pushback or closing)."""
    meaningful = [t for t in user_texts if not is_boilerplate_user_text(t)]
    if not meaningful:
        return []
    if len(meaningful) == 1:
        return [compact_snippet(meaningful[0], 110)]
    if len(meaningful) == 2:
        return [compact_snippet(meaningful[0], 95), compact_snippet(meaningful[1], 95)]

    rest = meaningful[1:]
    # Prefer a pushback/question/surprise turn in the rest of the session
    def _pick_score(msg: str) -> int:
        low = msg.lower()
        bonus = 0
        for cue in ("why", "wait", "actually", "doesn't", "don't", "broken", "wrong", "weird", "fail", "bug", "instead", "?"):
            if cue in low:
                bonus += 45
        return min(len(msg), 240) + bonus

    best_follow = max(rest, key=_pick_score)
    return [
        compact_snippet(meaningful[0], 95),
        compact_snippet(best_follow, 95),
    ]


def collect_ag_artifacts(path: Path) -> list[str]:
    """Find top-level .md artifacts and non-system images inside an Antigravity brain directory."""
    brain_dir = path.parent.parent.parent
    artifacts: list[str] = []
    if not brain_dir.is_dir():
        return artifacts
    try:
        for entry in sorted(brain_dir.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_file() and entry.suffix.lower() in (".md", ".png", ".jpg", ".jpeg", ".webp"):
                artifacts.append(scrub_text(str(entry)))
            elif entry.is_dir() and entry.name == "scratch":
                for sub in sorted(entry.iterdir()):
                    if sub.is_file() and sub.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                        artifacts.append(scrub_text(str(sub)))
    except OSError:
        pass
    return artifacts[:10]


def parse_session(path: Path, projects_root: Path | None = None) -> dict[str, Any]:
    agent = detect_agent(path)
    turns: list[dict[str, Any]] = []
    title = ""
    raw_project = ""
    cost_usd: float | None = None
    lines_added: int | None = None
    lines_removed: int | None = None
    models: set[str] = set()
    prs: list[str] = []
    pr_seen: set[str] = set()
    commits: list[str] = []
    files_touched: list[str] = []
    files_seen: set[str] = set()
    tool_counts = {"total": 0, "bash": 0, "edits": 0, "reads": 0, "external": 0, "other": 0}
    error_count = 0
    image_count = 0
    input_tokens = 0
    output_tokens = 0

    # Map tool_use_id -> tool_event dict so Claude/Codex tool_results attach directly
    pending_tools: dict[str, dict[str, Any]] = {}
    # For Antigravity: queue of recent tool_events waiting for paired GENERIC outputs
    ag_tool_queue: list[dict[str, Any]] = []

    def _add_pr(url: str) -> None:
        if url and url not in pr_seen:
            pr_seen.add(url)
            prs.append(url)

    def _add_files(paths_list: list[str]) -> None:
        for p in paths_list:
            if p not in files_seen:
                files_seen.add(p)
                files_touched.append(p)

    def _scan_text_for_prs_and_commits(text: str, cmd_hint: str = "") -> None:
        if not text:
            return
        # Only extract PR URLs from actual PR-creation/merge commands (avoid inflating from gh search or log scans)
        if re.search(r"\bgh\s+pr\s+(create|merge|edit|comment|close)\b", cmd_hint):
            for m in PR_URL_RE.finditer(text):
                _add_pr(m.group(0))
        # Git commit summary line: [branch abc1234] Commit message
        for m in re.finditer(r"^\[[^\]]+\s+([0-9a-f]{7,10})\]\s+(.+)$", text, re.MULTILINE):
            entry = f"{m.group(1)} {scrub_text(m.group(2).strip())[:90]}"
            if entry not in commits and len(commits) < 12:
                commits.append(entry)

    if agent == "claude":
        raw_project = infer_project_from_claude_dir(path.parent.name)
    elif agent == "antigravity":
        raw_project = "antigravity"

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
                    elif otype == "pr-link":
                        if isinstance(obj.get("prUrl"), str):
                            _add_pr(obj["prUrl"])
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
                        content = msg.get("content")
                        texts: list[str] = []
                        turn_tools: list[dict[str, Any]] = []
                        turn_images = 0

                        if isinstance(content, str):
                            texts.append(content)
                        elif isinstance(content, list):
                            for item in content:
                                if isinstance(item, str):
                                    texts.append(item)
                                elif isinstance(item, dict):
                                    itype = item.get("type", "")
                                    if itype in ("text", "input_text", "output_text") and isinstance(item.get("text"), str):
                                        texts.append(item["text"])
                                    elif itype == "image":
                                        turn_images += 1
                                        image_count += 1
                                    elif itype == "tool_use" and item.get("name"):
                                        tname = str(item["name"])
                                        cat = classify_tool(tname)
                                        tool_counts["total"] += 1
                                        tool_counts[cat] += 1
                                        summary, touched = summarize_tool_input(tname, item.get("input"))
                                        if cat == "edits":
                                            _add_files(touched)
                                        ev = {
                                            "name": tname,
                                            "category": cat,
                                            "input": summary,
                                            "output": "",
                                            "is_error": False,
                                        }
                                        turn_tools.append(ev)
                                        tid = item.get("id")
                                        if isinstance(tid, str):
                                            pending_tools[tid] = ev
                                    elif itype == "tool_result":
                                        tid = item.get("tool_use_id")
                                        res_text = extract_tool_result_text(item.get("content"))
                                        is_err = bool(item.get("is_error"))
                                        if is_err:
                                            error_count += 1
                                        if isinstance(tid, str) and tid in pending_tools:
                                            ev = pending_tools.pop(tid)
                                            ev["output"] = res_text
                                            ev["is_error"] = is_err
                                            _scan_text_for_prs_and_commits(res_text, ev.get("input", ""))
                                        else:
                                            _scan_text_for_prs_and_commits(res_text)

                        text = clean_prompt_wrappers("\n".join(t for t in texts if t).strip())
                        if otype == "user" and not text and turn_images == 0:
                            # Pure tool_result carrier message
                            continue
                        if text or turn_tools or turn_images:
                            turns.append(
                                {
                                    "role": otype,
                                    "text": text,
                                    "tool_events": turn_tools,
                                    "images": turn_images,
                                    "ts": obj.get("timestamp", ""),
                                }
                            )

                elif agent == "antigravity":
                    otype = obj.get("type")
                    if otype == "USER_INPUT":
                        text = clean_prompt_wrappers(str(obj.get("content") or ""))
                        if text:
                            if raw_project == "antigravity":
                                proj = extract_project_from_text(text)
                                if proj:
                                    raw_project = proj
                            turns.append(
                                {
                                    "role": "user",
                                    "text": text,
                                    "tool_events": [],
                                    "images": 0,
                                    "ts": obj.get("created_at", ""),
                                }
                            )
                    elif otype == "PLANNER_RESPONSE":
                        if isinstance(obj.get("model"), str):
                            models.add(obj["model"])
                        if isinstance(obj.get("input_tokens"), int):
                            input_tokens += obj["input_tokens"]
                        if isinstance(obj.get("output_tokens"), int):
                            output_tokens += obj["output_tokens"]
                        text = str(obj.get("content") or "").strip()
                        raw_calls = obj.get("tool_calls") or []
                        turn_tools = []
                        ag_tool_queue.clear()
                        for c in raw_calls:
                            if not isinstance(c, dict) or not c.get("name"):
                                continue
                            tname = str(c["name"])
                            args = c.get("args")
                            if raw_project == "antigravity" and args:
                                proj = extract_project_from_text(str(args))
                                if proj:
                                    raw_project = proj
                            cat = classify_tool(tname)
                            tool_counts["total"] += 1
                            tool_counts[cat] += 1
                            summary, touched = summarize_tool_input(tname, args)
                            if cat == "edits":
                                _add_files(touched)
                            ev = {
                                "name": tname,
                                "category": cat,
                                "input": summary,
                                "output": "",
                                "is_error": False,
                            }
                            turn_tools.append(ev)
                            ag_tool_queue.append(ev)
                        if text or turn_tools:
                            turns.append(
                                {
                                    "role": "assistant",
                                    "text": text,
                                    "tool_events": turn_tools,
                                    "images": 0,
                                    "ts": obj.get("created_at", ""),
                                }
                            )
                    elif otype == "GENERIC":
                        raw_out = str(obj.get("content") or "")
                        cleaned, is_err = parse_ag_generic_output(raw_out)
                        if raw_project == "antigravity":
                            proj = extract_project_from_text(cleaned[:500])
                            if proj:
                                raw_project = proj
                        if is_err:
                            error_count += 1
                        if ag_tool_queue:
                            ev = ag_tool_queue.pop(0)
                            ev["output"] = cleaned
                            ev["is_error"] = is_err
                            _scan_text_for_prs_and_commits(cleaned, ev.get("input", ""))
                        else:
                            _scan_text_for_prs_and_commits(cleaned)

                elif agent == "codex":
                    otype = obj.get("type")
                    payload = obj.get("payload") or {}
                    if otype == "session_meta" and isinstance(payload, dict):
                        cwd = payload.get("cwd")
                        if isinstance(cwd, str) and cwd:
                            raw_project = Path(cwd).name or cwd
                    elif otype == "response_item" and isinstance(payload, dict):
                        ptype = payload.get("type")
                        role = payload.get("role")
                        if ptype == "message" and role in ("user", "assistant"):
                            content = payload.get("content")
                            texts = []
                            if isinstance(content, str):
                                texts.append(content)
                            elif isinstance(content, list):
                                for it in content:
                                    if isinstance(it, dict) and it.get("type") in ("text", "input_text", "output_text") and isinstance(it.get("text"), str):
                                        texts.append(it["text"])
                            text = clean_prompt_wrappers("\n".join(texts).strip())
                            if text.startswith("# AGENTS.md") or "<INSTRUCTIONS>" in text[:120]:
                                continue
                            if text:
                                turns.append(
                                    {
                                        "role": role,
                                        "text": text,
                                        "tool_events": [],
                                        "images": 0,
                                        "ts": obj.get("timestamp", ""),
                                    }
                                )
                        elif ptype in ("custom_tool_call", "function_call") and payload.get("name"):
                            tname = str(payload["name"])
                            cat = classify_tool(tname)
                            tool_counts["total"] += 1
                            tool_counts[cat] += 1
                            raw_args = payload.get("arguments") or payload.get("input")
                            parsed_args: Any = raw_args
                            if isinstance(raw_args, str):
                                try:
                                    parsed_args = json.loads(raw_args)
                                except json.JSONDecodeError:
                                    parsed_args = raw_args
                            summary, touched = summarize_tool_input(tname, parsed_args)
                            if cat == "edits":
                                _add_files(touched)
                            ev = {
                                "name": tname,
                                "category": cat,
                                "input": summary,
                                "output": "",
                                "is_error": False,
                            }
                            call_id = payload.get("call_id")
                            if isinstance(call_id, str):
                                pending_tools[call_id] = ev
                            turns.append(
                                {
                                    "role": "assistant",
                                    "text": "",
                                    "tool_events": [ev],
                                    "images": 0,
                                    "ts": obj.get("timestamp", ""),
                                }
                            )
                        elif ptype in ("function_call_output", "custom_tool_call_output"):
                            call_id = payload.get("call_id")
                            out_text = str(payload.get("output") or "")
                            if isinstance(call_id, str) and call_id in pending_tools:
                                ev = pending_tools.pop(call_id)
                                ev["output"] = out_text
                                _scan_text_for_prs_and_commits(out_text, ev.get("input", ""))
                            else:
                                _scan_text_for_prs_and_commits(out_text)
    except OSError as exc:
        return {"error": str(exc), "path": str(path)}

    # Merge consecutive assistant tool-only turns for cleaner indexing
    merged: list[dict[str, Any]] = []
    for t in turns:
        if (
            merged
            and merged[-1]["role"] == "assistant"
            and t["role"] == "assistant"
            and not merged[-1]["text"]
            and not t["text"]
        ):
            merged[-1]["tool_events"].extend(t["tool_events"])
        else:
            merged.append(t)

    # Assign 1-based turn index
    for i, t in enumerate(merged, start=1):
        t["idx"] = i

    # Fallback project inference for Antigravity from early assistant text
    if agent == "antigravity" and raw_project == "antigravity":
        for t in merged[:12]:
            proj = extract_project_from_text(t["text"])
            if proj:
                raw_project = proj
                break

    project = normalize_project(raw_project, projects_root=projects_root)
    artifacts = collect_ag_artifacts(path) if agent == "antigravity" else []

    all_user_turns = [t for t in merged if t["role"] == "user" and (t["text"] or t["images"])]
    real_user_turns = [
        t for t in all_user_turns if t["images"] or (t["text"] and not is_boilerplate_user_text(t["text"]))
    ]
    user_turns = real_user_turns
    user_texts = [t["text"] for t in real_user_turns if t["text"]]
    raw_user_texts = [t["text"] for t in all_user_turns if t["text"]]
    assistant_turns = [t for t in merged if t["role"] == "assistant" and t["text"]]
    user_chars = sum(len(t) for t in user_texts)

    # Classify session_kind
    has_code_delta = (lines_added or 0) + (lines_removed or 0) > 0
    if tool_counts["edits"] >= 1 or has_code_delta or len(prs) > 0 or len(commits) > 0:
        session_kind = "build"
    elif tool_counts["bash"] + tool_counts["external"] >= 2 or tool_counts["total"] >= 4:
        session_kind = "investigation"
    else:
        session_kind = "chat"

    # Compute transparent signal_score for triage
    kind_base = {"build": 25, "investigation": 15, "chat": 0}[session_kind]
    effort_bonus = (
        min(15, int(cost_usd * 1.5))
        if cost_usd is not None
        else min(15, output_tokens // 2500)
    )
    score = (
        kind_base
        + min(28, len(user_turns) * 2)
        + min(15, user_chars // 400)
        + min(18, tool_counts["edits"] * 3)
        + min(15, tool_counts["external"] * 3)
        + min(10, error_count * 2)
        + min(16, len(prs) * 8)
        + effort_bonus
        + min(8, len(artifacts) * 3)
    )
    if image_count >= 2 and len(assistant_turns) <= 1:
        score = max(0, score - 20)
    if len(assistant_turns) == 0:
        score = 0

    stat = path.stat()
    mtime = dt.datetime.fromtimestamp(stat.st_mtime, tz=dt.timezone.utc).isoformat()
    sid = path.parent.parent.parent.name if agent == "antigravity" else path.stem

    meta_flag = is_meta_session(raw_user_texts, title)
    aborted_flag = len(assistant_turns) == 0 or (
        len(all_user_turns) <= 2
        and len(assistant_turns) <= 1
        and any("[Request interrupted by user" in t for t in raw_user_texts)
    )

    return {
        "id": sid,
        "agent": agent,
        "project": scrub_text(project or "unknown"),
        "raw_project": scrub_text(raw_project or "unknown"),
        "title": scrub_text(title),
        "modified_at": mtime,
        "size_kb": round(stat.st_size / 1024, 1),
        "session_kind": session_kind,
        "signal_score": score,
        "user_turns": len(user_turns),
        "user_chars": user_chars,
        "assistant_turns": len(assistant_turns),
        "tool_counts": tool_counts,
        "error_count": error_count,
        "image_count": image_count,
        "cost_usd": cost_usd,
        "lines_added": lines_added,
        "lines_removed": lines_removed,
        "input_tokens": input_tokens or None,
        "output_tokens": output_tokens or None,
        "prs": prs,
        "commits": commits,
        "files_touched": files_touched[:20],
        "artifacts": artifacts,
        "models": sorted(m for m in models if m != "<synthetic>"),
        "user_arc": build_user_arc(user_texts),
        "is_meta": meta_flag,
        "is_aborted": aborted_flag,
        "path": str(path),
        "turns": merged,
    }


def parse_agent_filter(agent_filter: str) -> set[str]:
    valid = {"claude", "antigravity", "codex"}
    raw = (agent_filter or "all").strip().lower()
    if raw == "all":
        return valid
    chosen = {p.strip() for p in raw.split(",") if p.strip()}
    invalid = chosen - valid
    if invalid:
        raise ValueError(f"Unknown agent(s): {', '.join(sorted(invalid))}. Choose from all, claude, antigravity, codex.")
    return chosen or valid


def discover_files(agent_filter: str, cutoff_ts: float) -> list[Path]:
    agents = parse_agent_filter(agent_filter)
    patterns: list[tuple[str, str]] = []
    if "claude" in agents:
        patterns.append(("claude", os.path.expanduser("~/.claude/projects/*/*.jsonl")))
    if "antigravity" in agents:
        patterns.append(("antigravity", os.path.expanduser("~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl")))
        patterns.append(("antigravity", os.path.expanduser("~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl")))
    if "codex" in agents:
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


def compact_list_entry(info: dict[str, Any]) -> dict[str, Any]:
    """Build a dense, readable session index record without bulky fields."""
    entry: dict[str, Any] = {
        "id": info["id"][:12],
        "agent": info["agent"],
        "project": info["project"],
        "date": info["modified_at"][:10],
        "kind": info["session_kind"],
        "score": info["signal_score"],
        "turns": f"{info['user_turns']}u/{info['assistant_turns']}a",
        "tools": {k: v for k, v in info["tool_counts"].items() if k != "total" and v > 0},
    }
    if info["title"]:
        entry["title"] = info["title"]
    if info["cost_usd"] is not None:
        entry["cost_usd"] = round(info["cost_usd"], 2)
    if info["lines_added"] or info["lines_removed"]:
        entry["lines"] = f"+{info['lines_added'] or 0}/-{info['lines_removed'] or 0}"
    if info["output_tokens"]:
        entry["out_tok"] = info["output_tokens"]
    if info["error_count"]:
        entry["errors"] = info["error_count"]
    if info["image_count"]:
        entry["images"] = info["image_count"]
    if info["prs"]:
        entry["prs"] = len(info["prs"])
    if info["artifacts"]:
        entry["artifacts"] = len(info["artifacts"])
    entry["user_arc"] = info["user_arc"]
    entry["path"] = scrub_text(info["path"])
    return entry


def cmd_list(args: argparse.Namespace) -> int:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    try:
        files = discover_files(args.agent, cutoff.timestamp())
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    proj_filter = (args.project or "").lower().strip()

    parsed: list[dict[str, Any]] = []
    filtered_noise = 0
    for f in files:
        info = parse_session(f)
        if "error" in info:
            continue
        if info["user_turns"] < args.min_turns:
            filtered_noise += 1
            continue
        if not args.include_meta and (info["is_meta"] or info["is_aborted"]):
            filtered_noise += 1
            continue
        if proj_filter:
            hay = " ".join([info["project"], info["raw_project"], info["title"], " ".join(info["user_arc"])]).lower()
            if proj_filter not in hay:
                continue
        parsed.append(info)

    project_counts: dict[str, int] = {}
    kind_counts: dict[str, int] = {}
    dates: list[str] = []
    for info in parsed:
        p = info["project"]
        project_counts[p] = project_counts.get(p, 0) + 1
        k = info["session_kind"]
        kind_counts[k] = kind_counts.get(k, 0) + 1
        dates.append(info["modified_at"][:10])

    if args.sort == "signal":
        parsed.sort(key=lambda x: (x["signal_score"], x["modified_at"]), reverse=True)
    else:
        parsed.sort(key=lambda x: x["modified_at"], reverse=True)

    shown_list = parsed[: args.limit]
    compact_sessions = [compact_list_entry(s) for s in shown_list]

    meta = {
        "days": args.days,
        "agent": args.agent,
        "sort": args.sort,
        "total_in_window": len(parsed),
        "filtered_meta_or_empty": filtered_noise,
        "shown": len(compact_sessions),
        "truncated": len(parsed) > len(compact_sessions),
        "date_range": [min(dates), max(dates)] if dates else [],
        "kinds": kind_counts,
        "projects": dict(sorted(project_counts.items(), key=lambda kv: kv[1], reverse=True)),
    }

    # Format with 1-line-per-session inside "sessions" so 50+ sessions stay compact and avoid shell truncation
    lines = ["{", f'  "meta": {json.dumps(meta, ensure_ascii=False)},', '  "sessions": [']
    for idx, item in enumerate(compact_sessions):
        comma = "," if idx < len(compact_sessions) - 1 else ""
        lines.append(f"    {json.dumps(item, ensure_ascii=False)}{comma}")
    lines.append("  ]")
    lines.append("}")
    print("\n".join(lines))
    return 0


def format_short_ts(ts: str) -> str:
    if not ts:
        return ""
    m = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})", ts)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    return ts[:16]


def score_tool_event(ev: dict[str, Any]) -> int:
    """Rank tool events so real proof (errors, PRs, benchmarks, external APIs, edits) beats routine plumbing."""
    if ev.get("name") in NOISY_TOOL_NAMES:
        return -50
    out = ev.get("output") or ""
    inp = ev.get("input") or ""
    if any(m in out for m in CLASSIFIER_NOISE_MARKERS):
        return -50

    score = 0
    cat = ev["category"]
    if ev.get("is_error"):
        # Deprioritize trivial shell typo / missing file errors vs real runtime/test errors
        if "Exit code 127" in out or "no such file or directory" in out.lower():
            score += 8
        else:
            score += 45
    if cat == "external":
        score += 40
    elif cat == "bash":
        score += 22
    elif cat == "edits":
        score += 8
    elif cat == "reads":
        score -= 10
    if PR_URL_RE.search(out) or "git commit" in inp or "gh pr" in inp:
        score += 48
    if re.search(r"(\$\d|\d+%|\b\d+\s*/\s*\d+\b|\bpassed\b|\bfailed\b|\bunknown\b|http[s]?://)", out, re.I):
        score += 22
    if out.strip():
        score += 5
    return score


def format_evidence(info: dict[str, Any], max_chars: int = 16000) -> str:
    # 1. Header & Hard Metadata
    header_lines = [
        f"# Session Evidence ({info['agent']})",
        f"- **Session ID:** `{info['id']}`",
        f"- **Project:** `{info['project']}`"
        + (f" (worktree: `{info['raw_project']}`)" if info["raw_project"] != info["project"] else ""),
        f"- **Modified:** {info['modified_at'][:19]}Z | **Kind:** `{info['session_kind']}` | **Signal:** {info['signal_score']}",
        f"- **Turns:** {info['user_turns']} user ({info['user_chars']} chars) / {info['assistant_turns']} assistant",
    ]
    if info.get("title"):
        header_lines.append(f"- **Title:** {info['title']}")
    if info.get("models"):
        header_lines.append(f"- **Models:** {', '.join(info['models'])}")
    stats_parts: list[str] = []
    if info.get("cost_usd") is not None:
        stats_parts.append(f"${info['cost_usd']:.2f}")
    if info.get("lines_added") is not None or info.get("lines_removed") is not None:
        stats_parts.append(f"+{info.get('lines_added') or 0}/-{info.get('lines_removed') or 0} lines")
    if info.get("output_tokens"):
        stats_parts.append(f"{info['output_tokens']:,} out tokens")
    if info.get("error_count"):
        stats_parts.append(f"{info['error_count']} tool errors")
    if info.get("image_count"):
        stats_parts.append(f"{info['image_count']} user images")
    if stats_parts:
        header_lines.append(f"- **Stats:** {' | '.join(stats_parts)}")
    if info.get("prs"):
        header_lines.append(f"- **PRs:** {', '.join(info['prs'])}")
    if info.get("commits"):
        header_lines.append(f"- **Commits:** {'; '.join(info['commits'][:6])}")
    if info.get("files_touched"):
        short_files = [Path(p).name if len(p) > 48 else p for p in info["files_touched"][:12]]
        header_lines.append(f"- **Files edited:** {', '.join(short_files)}")
    if info.get("artifacts"):
        header_lines.append(f"- **Artifacts on disk:** {', '.join(info['artifacts'][:6])}")
    header_lines.append(f"- **Path:** `{scrub_text(info['path'])}`")
    header = "\n".join(header_lines) + "\n"

    remaining = max(3000, max_chars - len(header))
    user_budget = int(remaining * 0.45)
    tool_budget = int(remaining * 0.35)
    asst_budget = max(800, remaining - user_budget - tool_budget)

    # 2. User Trail (ALL real human user turns, preserving middle!)
    user_turns = [
        t
        for t in info["turns"]
        if t["role"] == "user" and (t["images"] or (t["text"] and not is_boilerplate_user_text(t["text"])))
    ]
    per_user_cap = max(240, min(900, user_budget // max(1, len(user_turns))))
    user_lines = ["\n## 1. User Trail (Primary Source — all user messages in order)"]
    used_u = 0
    for t in user_turns:
        txt = scrub_text(t["text"])
        if len(txt) > per_user_cap:
            head = int(per_user_cap * 0.65)
            tail = per_user_cap - head
            txt = f"{txt[:head]} …[trimmed]… {txt[-tail:]}"
        img_note = f" [+{t['images']} image(s)]" if t["images"] else ""
        ts = format_short_ts(t["ts"])
        ts_str = f" ({ts})" if ts else ""
        block = f"- **[T{t['idx']} USER{ts_str}]**{img_note} {txt}"
        if used_u + len(block) > user_budget and len(user_lines) > 1:
            # Keep compact 1-line stub rather than dropping middle turns completely
            stub = f"- **[T{t['idx']} USER]**{img_note} {compact_snippet(t['text'], 90)}"
            user_lines.append(stub)
            used_u += len(stub) + 1
        else:
            user_lines.append(block)
            used_u += len(block) + 1

    # 3. Execution Receipts (Hard Tool/Command/API Evidence)
    tool_lines = ["\n## 2. Execution Receipts (Hard Tool/Command/API Outputs)"]
    all_ev: list[tuple[int, int, dict[str, Any]]] = []
    for t in info["turns"]:
        for ev in t.get("tool_events") or []:
            if ev["category"] == "reads" and not ev.get("is_error"):
                continue
            sc = score_tool_event(ev)
            if sc > 0:
                all_ev.append((sc, t["idx"], ev))

    # Pick top-scored events, then sort chronologically by turn index
    all_ev.sort(key=lambda x: (x[0], -x[1]), reverse=True)
    selected_ev: list[tuple[int, dict[str, Any]]] = []
    used_t = 0
    for sc, tidx, ev in all_ev:
        err_tag = " ERROR" if ev.get("is_error") else ""
        inp = compact_snippet(ev["input"], 140)
        out = scrub_text((ev.get("output") or "").strip())
        if len(out) > 320:
            out = f"{out[:220]} … {out[-90:]}"
        out_one_line = re.sub(r"\s+", " ", out)
        line = f"- **[T{tidx} {ev['name']}{err_tag}]** `{inp}`"
        if out_one_line:
            line += f"\n  ↳ {out_one_line}"
        if used_t + len(line) > tool_budget:
            if len(selected_ev) >= 4:
                continue
            break
        selected_ev.append((tidx, line))
        used_t += len(line) + 1

    selected_ev.sort(key=lambda x: x[0])
    if selected_ev:
        tool_lines.extend(line for _, line in selected_ev)
    else:
        tool_lines.append("- *(No substantive command, edit, or external tool outputs recorded in this session.)*")

    # 4. Condensed Assistant Outcomes (Strictly Supporting Context)
    asst_lines = [
        "\n## 3. Assistant Outcomes (Supporting Context Only — verify against sections 1 & 2; never mine standalone AI advice)",
        "> Use `scan_logs.py turn \"<path>\" <turn_idx>` to inspect any turn verbatim.",
    ]
    asst_turns = [t for t in info["turns"] if t["role"] == "assistant" and t["text"]]
    # Prefer turns that had tool calls or sit at the end of the session
    scored_asst: list[tuple[int, dict[str, Any]]] = []
    total_a = len(asst_turns)
    for pos, t in enumerate(asst_turns):
        sc = 0
        if t.get("tool_events"):
            sc += 25
        if pos >= max(0, total_a - 3):
            sc += 20
        if pos == 0:
            sc += 5
        if re.search(r"(\$\d|\b\d+\s*/\s*\d+\b|https?://|error|fixed|shipped|bug|cause)", t["text"], re.I):
            sc += 15
        scored_asst.append((sc, t))

    scored_asst.sort(key=lambda x: (x[0], x[1]["idx"]), reverse=True)
    picked_asst: list[tuple[int, str]] = []
    used_a = 0
    for _, t in scored_asst:
        txt = scrub_text(t["text"])
        if len(txt) > 420:
            txt = f"{txt[:290]} …[trimmed]… {txt[-110:]}"
        txt = re.sub(r"\n{2,}", " / ", txt)
        block = f"- **[T{t['idx']} ASSISTANT]** {txt}"
        if used_a + len(block) > asst_budget:
            if len(picked_asst) >= 3:
                continue
            break
        picked_asst.append((t["idx"], block))
        used_a += len(block) + 1

    picked_asst.sort(key=lambda x: x[0])
    asst_lines.extend(b for _, b in picked_asst)

    return header + "\n".join(user_lines) + "\n" + "\n".join(tool_lines) + "\n" + "\n".join(asst_lines) + "\n"


def cmd_evidence(args: argparse.Namespace) -> int:
    path = Path(os.path.expanduser(args.session_path))
    if not path.exists():
        print(f"Error: session file not found: {path}", file=sys.stderr)
        return 1

    info = parse_session(path)
    if "error" in info:
        print(f"Error parsing session: {info['error']}", file=sys.stderr)
        return 1

    print(format_evidence(info, max_chars=args.max_chars))
    return 0


def parse_turn_spec(spec: str, max_idx: int) -> tuple[int, int]:
    spec = spec.strip().lstrip("Tt")
    if "-" in spec:
        a, b = spec.split("-", 1)
        start, end = int(a), int(b)
    else:
        start = end = int(spec)
    start = max(1, min(start, max_idx))
    end = max(start, min(end, max_idx))
    return start, end


def cmd_turn(args: argparse.Namespace) -> int:
    path = Path(os.path.expanduser(args.session_path))
    if not path.exists():
        print(f"Error: session file not found: {path}", file=sys.stderr)
        return 1

    info = parse_session(path)
    if "error" in info:
        print(f"Error parsing session: {info['error']}", file=sys.stderr)
        return 1

    turns = info["turns"]
    if not turns:
        print("Error: session has no turns.", file=sys.stderr)
        return 1

    try:
        start, end = parse_turn_spec(args.turn_spec, len(turns))
    except ValueError:
        print(f"Error: invalid turn spec '{args.turn_spec}'. Use e.g. '12' or '12-15'.", file=sys.stderr)
        return 1

    out_parts = [f"# Verbatim Turn(s) T{start}" + (f"-T{end}" if end > start else "") + f" ({info['agent']} / {info['project']})"]
    for t in turns[start - 1 : end]:
        ts = format_short_ts(t["ts"])
        role_label = t["role"].upper()
        if t["role"] == "user" and t["text"].startswith("This session is being continued from a previous conversation"):
            role_label = "COMPACT_SUMMARY"
        header = f"\n## [T{t['idx']} {role_label}" + (f" · {ts}" if ts else "") + "]"
        out_parts.append(header)
        if t["images"]:
            out_parts.append(f"*(User attached {t['images']} image(s))*")
        if t["text"]:
            out_parts.append(scrub_text(t["text"]))
        for ev in t.get("tool_events") or []:
            err_tag = " [ERROR]" if ev.get("is_error") else ""
            out_parts.append(f"\n### Tool: {ev['name']}{err_tag}")
            if ev["input"]:
                out_parts.append(f"Input: `{scrub_text(ev['input'])}`")
            if ev.get("output"):
                out_parts.append(f"Output:\n```\n{scrub_text(ev['output'][:3000])}\n```")

    full = "\n".join(out_parts)
    if len(full) > args.max_chars:
        full = full[: args.max_chars] + f"\n\n...[truncated at {args.max_chars} chars]..."
    print(full)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evidence-first session log scanner for worthshare.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List recent coding-agent sessions with effort/signal metadata.")
    p_list.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7).")
    p_list.add_argument("--agent", type=str, default="all", help="Agent filter: all, or comma-separated claude,antigravity,codex.")
    p_list.add_argument("--project", type=str, default="", help="Filter by project or user-arc substring.")
    p_list.add_argument("--limit", type=int, default=25, help="Max sessions to return (default: 25).")
    p_list.add_argument("--min-turns", type=int, default=2, help="Min user turns (default: 2).")
    p_list.add_argument("--sort", choices=["signal", "recent"], default="signal", help="Sort order (default: signal).")
    p_list.add_argument("--include-meta", action="store_true", help="Include worthshare meta and aborted sessions.")
    p_list.set_defaults(func=cmd_list)

    p_ev = sub.add_parser("evidence", help="Produce an evidence-first digest (full user trail + tool receipts + compact outcomes).")
    p_ev.add_argument("session_path", help="Path to a session JSONL file.")
    p_ev.add_argument("--max-chars", type=int, default=10000, help="Max output characters (default: 10000).")
    p_ev.set_defaults(func=cmd_evidence)

    p_dig = sub.add_parser("digest", help="Alias for evidence.")
    p_dig.add_argument("session_path", help="Path to a session JSONL file.")
    p_dig.add_argument("--max-chars", type=int, default=10000, help="Max output characters (default: 10000).")
    p_dig.set_defaults(func=cmd_evidence)

    p_turn = sub.add_parser("turn", help="Inspect one turn or range (e.g. '12' or '12-14') verbatim with tool outputs.")
    p_turn.add_argument("session_path", help="Path to a session JSONL file.")
    p_turn.add_argument("turn_spec", help="Turn number or range (e.g. 12 or 12-15).")
    p_turn.add_argument("--max-chars", type=int, default=12000, help="Max output characters (default: 12000).")
    p_turn.set_defaults(func=cmd_turn)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
