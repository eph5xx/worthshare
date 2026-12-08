#!/usr/bin/env python3
"""Unit tests for skills/post-studio/scripts/build_studio.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import build_studio  # noqa: E402


SAMPLE_V2 = {
    "generated_at": "2026-12-08T15:25:00Z",
    "facture_file": "~/.worthshare/facture/2026-12-08.md",
    "trends_file": None,
    "drafts": [
        {
            "id": "D1",
            "platform": "x",
            "format": "single",
            "facture_id": "Q1",
            "facture_title": "ToS self-own",
            "idea": "Copying boilerplate legal clauses can outlaw your own product.",
            "target_metric": "laugh_share",
            "angle": "Dry self-own",
            "receipts": ["Banned lead lists while selling lead lists"],
            "content": "just found a self-own in our terms of service.",
            "thread_posts": [],
            "media_idea": "",
            "privacy_note": "Public-safe",
            "status": "draft",
        },
        {
            "id": "D2",
            "platform": "x",
            "format": "thread",
            "facture_id": "F3",
            "facture_title": "Closed two PRs unmerged",
            "idea": "Skipping scope questions costs more than answering them.",
            "target_metric": "war_story_replies",
            "angle": "Agent scope creep",
            "receipts": ["$15.22 session produced +794/-266 lines"],
            "content": "",
            "thread_posts": [
                "skipped upfront questions with claude.",
                "closed both PRs unmerged after $15.22.",
            ],
            "media_idea": "",
            "privacy_note": "[CHECK PRIVACY] Confirm sharing repo name",
            "status": "ready",
        },
        {
            "id": "D3",
            "platform": "linkedin",
            "format": "post",
            "facture_id": "F1",
            "facture_title": "30-account email farm",
            "idea": "Free AI tiers attract farms unless scoped and gated by SSO.",
            "target_metric": "bookmark_save",
            "angle": "Postmortem",
            "receipts": ["30 farm accounts across 4 domains"],
            "content": "4 new signups in an hour felt like traction.\nTurned out to be an email farm.\n\nDetails follow. </script><script>alert(1)</script>",
            "thread_posts": [],
            "media_idea": "Screenshot of the live DB query count",
            "privacy_note": "Public-safe",
            "status": "draft",
        },
    ],
    "skipped_candidates": [
        {"facture_id": "Q4", "reason": "No transferable idea beyond internal chore"}
    ],
}


class BuildStudioTests(unittest.TestCase):
    def test_build_html_contains_wall_brand_icons_beige_photo_and_no_violet(self) -> None:
        html = build_studio.build_html(SAMPLE_V2)
        # Warm limewash-ochre beige ground
        self.assertIn("--bg: #f4efe5;", html)
        # Real X and LinkedIn brand colors and SVG paths
        self.assertIn("#0a66c2", html.lower())
        self.assertIn("#0f1419", html.lower())
        self.assertIn("brand-svg-x", html)
        self.assertIn("brand-svg-li", html)
        # Wall of posts + embedded CC0 editorial masthead photo + focus editor modal
        self.assertIn('class="wall"', html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn('id="editor-modal"', html)
        # Zero violet/lavender leftovers
        self.assertNotIn("#ede9fe", html.lower())
        self.assertNotIn("#5b21b6", html.lower())
        # V2 fields supported in runtime
        self.assertIn("METRIC_LABELS", html)
        self.assertIn("linkedinHookLen", html)

    def test_local_draft_media_path_is_embedded_as_data_uri(self) -> None:
        masthead = SCRIPT_DIR.parent / "assets" / "masthead.jpg"
        self.assertTrue(masthead.is_file())
        payload = json.loads(json.dumps(SAMPLE_V2))
        payload["drafts"][0]["media_path"] = str(masthead)
        html = build_studio.build_html(payload)
        self.assertIn('"_embedded_image": "data:image/jpeg;base64,', html)

    def test_script_closing_tag_is_escaped(self) -> None:
        html = build_studio.build_html(SAMPLE_V2)
        self.assertNotIn("</script><script>alert(1)</script>", html)
        self.assertIn("<\\/script><script>alert(1)<\\/script>", html)

    def test_legacy_v1_payload_compiles_cleanly(self) -> None:
        legacy = {
            "generated_at": "2026-12-01T10:00:00Z",
            "facture_file": "~/.worthshare/facture/2026-12-01.md",
            "drafts": [
                {
                    "id": "D1",
                    "platform": "x",
                    "format": "single",
                    "facture_id": "F1",
                    "facture_title": "Legacy draft",
                    "angle": "Simple angle",
                    "receipts": ["One receipt"],
                    "content": "hello world",
                    "thread_posts": [],
                    "media_idea": "",
                    "privacy_note": "Public-safe",
                    "status": "draft",
                }
            ],
        }
        html = build_studio.build_html(legacy)
        self.assertIn("Legacy draft", html)
        self.assertNotIn("__WORTHSHARE_JSON__", html)
        self.assertNotIn("__MASTHEAD_PHOTO_HTML__", html)

    def test_cli_builds_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            in_file = tmp_path / "drafts.json"
            out_file = tmp_path / "studio.html"
            in_file.write_text(json.dumps(SAMPLE_V2), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "build_studio.py"), "--input", str(in_file), "--output", str(out_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(out_file.exists())
            self.assertIn("3 drafts from drafts.json", proc.stdout)
            self.assertIn("Worthshare Studio", out_file.read_text(encoding="utf-8"))

    def test_cli_rejects_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            in_file = tmp_path / "bad.json"
            in_file.write_text("{not valid json", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "build_studio.py"), "--input", str(in_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("invalid JSON", proc.stderr)


if __name__ == "__main__":
    unittest.main()
