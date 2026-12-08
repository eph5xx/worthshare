#!/usr/bin/env python3
"""Unit tests for scan_logs.py (stdlib only)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scan_logs  # noqa: E402


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


class TestNormalizationAndHelpers(unittest.TestCase):
    def test_normalize_project_worktrees_and_domains(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "ephx.dev").mkdir()
            self.assertEqual(scan_logs.normalize_project("biviu-2", root), "biviu")
            self.assertEqual(scan_logs.normalize_project("biviu-12", root), "biviu")
            self.assertEqual(scan_logs.normalize_project("ephx-dev", root), "ephx.dev")
            self.assertEqual(scan_logs.normalize_project("unknown-dev", root), "unknown-dev")

    def test_extract_project_ignores_null(self) -> None:
        self.assertIsNone(scan_logs.extract_project_from_text("redirect to /dev/null"))
        self.assertEqual(scan_logs.extract_project_from_text("cd /Users/a/projects/antilarp && ls"), "antilarp")

    def test_meta_session_detection(self) -> None:
        self.assertTrue(scan_logs.is_meta_session(["/session-mining"], ""))
        self.assertTrue(scan_logs.is_meta_session(["<command-name>/social-trends</command-name>"], ""))
        self.assertFalse(scan_logs.is_meta_session(["Fix the Snyk W011 warning"], ""))

    def test_parse_turn_spec(self) -> None:
        self.assertEqual(scan_logs.parse_turn_spec("T5", 20), (5, 5))
        self.assertEqual(scan_logs.parse_turn_spec("3-7", 20), (3, 7))
        self.assertEqual(scan_logs.parse_turn_spec("0-99", 10), (1, 10))

    def test_parse_agent_filter_multi(self) -> None:
        self.assertEqual(scan_logs.parse_agent_filter("claude,antigravity"), {"claude", "antigravity"})
        self.assertEqual(scan_logs.parse_agent_filter("all"), {"claude", "antigravity", "codex"})
        with self.assertRaises(ValueError):
            scan_logs.parse_agent_filter("claude,bogus")

    def test_gh_search_prs_do_not_inflate_pr_count(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".claude" / "projects" / "-Users-alice-projects-tweakidea" / "sess-search.jsonl"
            write_jsonl(
                p,
                [
                    {"type": "user", "message": {"content": "Search existing PRs on GitHub"}},
                    {
                        "type": "assistant",
                        "message": {
                            "model": "claude-opus-5-5",
                            "content": [
                                {"type": "text", "text": "Searching."},
                                {
                                    "type": "tool_use",
                                    "id": "s1",
                                    "name": "Bash",
                                    "input": {"command": "gh search prs --author eph5xx"},
                                },
                                {
                                    "type": "tool_use",
                                    "id": "c1",
                                    "name": "Bash",
                                    "input": {"command": "gh pr create --title 'Fix W011'"},
                                },
                            ],
                        },
                    },
                    {
                        "type": "user",
                        "message": {
                            "content": [
                                {
                                    "type": "tool_result",
                                    "tool_use_id": "s1",
                                    "content": "https://github.com/eph5xx/old/pull/1\nhttps://github.com/eph5xx/old/pull/2",
                                },
                                {
                                    "type": "tool_result",
                                    "tool_use_id": "c1",
                                    "content": "https://github.com/eph5xx/tweakidea/pull/58",
                                },
                            ]
                        },
                    },
                    {
                        "type": "user",
                        "message": {
                            "content": "This session is being continued from a previous conversation that ran out of context. Summary..."
                        },
                    },
                    {"type": "user", "message": {"content": "Looks good, ship it."}},
                    {"type": "assistant", "message": {"model": "claude-opus-5-5", "content": "Shipped."}},
                ],
            )
            info = scan_logs.parse_session(p)
            self.assertEqual(info["prs"], ["https://github.com/eph5xx/tweakidea/pull/58"])
            # Compaction summary must not inflate user_turns
            self.assertEqual(info["user_turns"], 2)


class TestClaudeAndAntigravityParsing(unittest.TestCase):
    def test_claude_build_session_evidence_and_middle_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".claude" / "projects" / "-Users-alice-projects-biviu-3" / "sess-build.jsonl"
            rows: list[dict] = [
                {"type": "ai-title", "aiTitle": "RAG lake prototype"},
                {
                    "type": "pr-link",
                    "prNumber": 262,
                    "prUrl": "https://github.com/eph5xx/biviu/pull/262",
                },
                {
                    "type": "cost-state",
                    "totalCostUSD": 12.34,
                    "totalLinesAdded": 450,
                    "totalLinesRemoved": 30,
                },
                # Boilerplate user message that must be filtered from user_arc & user trail
                {
                    "type": "user",
                    "timestamp": "2026-12-04T12:00:00Z",
                    "message": {"content": "<command-name>/effort</command-name>"},
                },
                {
                    "type": "user",
                    "timestamp": "2026-12-04T12:01:00Z",
                    "message": {"content": "Let's build a SQLite document lake where tables only read the lake."},
                },
                {
                    "type": "assistant",
                    "timestamp": "2026-12-04T12:02:00Z",
                    "message": {
                        "model": "claude-opus-5-5",
                        "content": [
                            {"type": "text", "text": "Creating the store."},
                            {
                                "type": "tool_use",
                                "id": "tu_1",
                                "name": "Edit",
                                "input": {"file_path": "/Users/alice/projects/biviu/lake/store.ts"},
                            },
                            {
                                "type": "tool_use",
                                "id": "tu_2",
                                "name": "Bash",
                                "input": {"command": "node lake/fill.ts"},
                            },
                        ],
                    },
                },
                {
                    "type": "user",
                    "timestamp": "2026-12-04T12:03:00Z",
                    "message": {
                        "content": [
                            {"type": "tool_result", "tool_use_id": "tu_1", "content": "ok"},
                            {
                                "type": "tool_result",
                                "tool_use_id": "tu_2",
                                "is_error": True,
                                "content": "ERROR: 3 previously filled cells flipped back to unknown",
                            },
                        ]
                    },
                },
            ]
            # Add 15 middle user/assistant turns to confirm middle user turns are NEVER dropped
            for i in range(1, 16):
                rows.append(
                    {
                        "type": "user",
                        "timestamp": f"2026-12-04T12:{10+i:02d}:00Z",
                        "message": {"content": f"MIDDLE_USER_CHECK_{i}: why did chunking break row {i}?"},
                    }
                )
                rows.append(
                    {
                        "type": "assistant",
                        "timestamp": f"2026-12-04T12:{10+i:02d}:30Z",
                        "message": {"model": "claude-opus-5-5", "content": f"Explaining step {i}."},
                    }
                )
            write_jsonl(p, rows)

            info = scan_logs.parse_session(p)
            self.assertEqual(info["agent"], "claude")
            self.assertEqual(info["project"], "biviu")
            self.assertEqual(info["raw_project"], "biviu-3")
            self.assertEqual(info["session_kind"], "build")
            self.assertEqual(info["prs"], ["https://github.com/eph5xx/biviu/pull/262"])
            self.assertEqual(info["error_count"], 1)
            self.assertEqual(info["tool_counts"]["edits"], 1)
            self.assertEqual(info["tool_counts"]["bash"], 1)
            self.assertFalse(any("<command-name>" in s for s in info["user_arc"]))

            ev_text = scan_logs.format_evidence(info, max_chars=8000)
            self.assertIn("MIDDLE_USER_CHECK_8", ev_text)
            self.assertIn("MIDDLE_USER_CHECK_15", ev_text)
            self.assertIn("3 previously filled cells flipped back to unknown", ev_text)
            self.assertIn("https://github.com/eph5xx/biviu/pull/262", ev_text)

    def test_claude_chat_only_session_classification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".claude" / "projects" / "-Users-alice-projects-biviu" / "sess-chat.jsonl"
            write_jsonl(
                p,
                [
                    {"type": "user", "message": {"content": "Do my 90 MCP tools overload context?"}},
                    {
                        "type": "assistant",
                        "message": {
                            "model": "claude-opus-5-5",
                            "content": "Mostly no. Run /context to check exact numbers.",
                        },
                    },
                    {"type": "user", "message": {"content": "Okay thanks."}},
                    {"type": "assistant", "message": {"model": "claude-opus-5-5", "content": "You're welcome."}},
                ],
            )
            info = scan_logs.parse_session(p)
            self.assertEqual(info["session_kind"], "chat")
            self.assertEqual(info["tool_counts"]["total"], 0)

    def test_antigravity_tokens_generic_errors_and_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            brain = Path(td) / ".gemini" / "antigravity-cli" / "brain" / "ag-12345678"
            log_path = brain / ".system_generated" / "logs" / "transcript.jsonl"
            (brain / "plan.md").parent.mkdir(parents=True, exist_ok=True)
            (brain / "plan.md").write_text("# Plan", encoding="utf-8")
            write_jsonl(
                log_path,
                [
                    {
                        "type": "USER_INPUT",
                        "created_at": "2026-12-08T10:00:00Z",
                        "content": "<USER_REQUEST>Fix Snyk W011 in tweakidea</USER_REQUEST>",
                    },
                    {
                        "type": "PLANNER_RESPONSE",
                        "created_at": "2026-12-08T10:00:05Z",
                        "model": "gemini-4-neon-high",
                        "input_tokens": 5000,
                        "output_tokens": 3200,
                        "content": "Running tests first.",
                        "tool_calls": [
                            {
                                "name": "run_command",
                                "args": {"CommandLine": "pytest /Users/alice/projects/tweakidea/tests"},
                            }
                        ],
                    },
                    {
                        "type": "GENERIC",
                        "created_at": "2026-12-08T10:00:08Z",
                        "content": "Created At: x\nCompleted At: y\nCommand exited with code 1\nFAILED test_hnsearch.py::test_empty_query\nSECRET_TOKEN=supersecret123456",
                    },
                    {
                        "type": "USER_INPUT",
                        "created_at": "2026-12-08T10:01:00Z",
                        "content": "<USER_REQUEST>Require non-empty query then.</USER_REQUEST>",
                    },
                    {
                        "type": "PLANNER_RESPONSE",
                        "created_at": "2026-12-08T10:01:10Z",
                        "model": "gemini-4-neon-high",
                        "input_tokens": 6000,
                        "output_tokens": 2800,
                        "content": "Done.",
                        "tool_calls": [
                            {
                                "name": "edit_file",
                                "args": {"Path": "/Users/alice/projects/tweakidea/hnsearch.py"},
                            }
                        ],
                    },
                ],
            )

            info = scan_logs.parse_session(log_path)
            self.assertEqual(info["agent"], "antigravity")
            self.assertEqual(info["project"], "tweakidea")
            self.assertEqual(info["session_kind"], "build")
            self.assertEqual(info["output_tokens"], 6000)
            self.assertEqual(info["error_count"], 1)
            self.assertTrue(any("plan.md" in a for a in info["artifacts"]))

            # Test `turn` zoom-in subcommand + secret scrubbing
            buf = io.StringIO()
            args = scan_logs.build_parser().parse_args(["turn", str(log_path), "2"])
            with redirect_stdout(buf):
                rc = scan_logs.cmd_turn(args)
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("FAILED test_hnsearch.py::test_empty_query", out)
            self.assertNotIn("supersecret123456", out)
            self.assertIn("[REDACTED]", out)


if __name__ == "__main__":
    unittest.main()
