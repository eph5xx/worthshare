#!/usr/bin/env python3
"""Unit tests for validate_drafts.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
VALIDATOR_PATH = SCRIPTS_DIR / "validate_drafts.py"
STUDIO_SCRIPT = SCRIPTS_DIR.parent.parent / "post-studio" / "scripts" / "build_studio.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vd = load_module(VALIDATOR_PATH, "validate_drafts")


def make_clean_batch() -> dict:
    return {
        "generated_at": "2026-12-08T15:00:00Z",
        "facture_file": "~/.worthshare/facture/2026-12-08.md",
        "trends_file": None,
        "drafts": [
            {
                "id": "D1",
                "platform": "x",
                "format": "single",
                "facture_id": "Q1",
                "facture_title": "Biviu Terms of Service accidentally banned lead lists",
                "idea": "Copying payment-processor compliance boilerplate without reading it can accidentally ban your own core product.",
                "target_metric": "laugh_share",
                "angle": "Dry self-own on legal copy-paste",
                "receipts": [
                    "Biviu Terms of Service banned 'building lead or contact lists'",
                    "Narrowed in PR #235 after copying it to satisfy Polar.sh AUP",
                ],
                "content": "just realized our Terms of Service literally banned \"building lead or contact lists\" - which is what my product sells.\n\ncopied boilerplate to keep our payment processor happy and banned myself.",
                "thread_posts": [],
                "media_idea": "",
                "privacy_note": "Public-safe",
                "status": "draft",
            },
            {
                "id": "D2",
                "platform": "x",
                "format": "thread",
                "facture_id": "F4",
                "facture_title": "Distributing tweakidea across agent skill directories",
                "idea": "Static security scanners on agent skill directories flag harmless HTML sprites as prompt injection while bots upsell paid review tiers.",
                "target_metric": "reply_debate",
                "angle": "Lead with the SVG false positive, then the paid bot upsell",
                "receipts": [
                    "SkillSpector flagged <svg width='0' height='0'> as 'Hidden Instructions'",
                    "hol-guard bot pitched a paid 'HOL Gold' plan right after CI went 88/100",
                ],
                "content": "an agent skill scanner just flagged my <svg width=\"0\" height=\"0\"> icon sprite as \"Hidden Instructions.\"\n\nthe agent-skill directory ecosystem is already turning into 2015 SEO directories.\n\n---\n\nright after fixing another directory's manifest check (74 -> 88/100), a bot immediately commented pitching a paid \"HOL Gold\" tier for 48h priority review.",
                "thread_posts": [
                    "an agent skill scanner just flagged my <svg width=\"0\" height=\"0\"> icon sprite as \"Hidden Instructions.\"\n\nthe agent-skill directory ecosystem is already turning into 2015 SEO directories.",
                    "right after fixing another directory's manifest check (74 -> 88/100), a bot immediately commented pitching a paid \"HOL Gold\" tier for 48h priority review.",
                ],
                "media_idea": "Screenshot of the SkillSpector 'Hidden Instructions' comment on public PR #1956",
                "privacy_note": "Public-safe",
                "status": "draft",
            },
            {
                "id": "D3",
                "platform": "linkedin",
                "format": "post",
                "facture_id": "F2",
                "facture_title": "Pushing back on RAG chunking with whole-page Haiku reads",
                "idea": "Coding agents still default to RAG chunking out of habit even when whole-page reads are cheaper, faster, and expose silent HTML parser drops.",
                "target_metric": "bookmark_save",
                "angle": "Challenge default RAG chunking with concrete unit economics and the parser plot twist",
                "receipts": [
                    "Whole-page Haiku read 33 pages and filled 30 cells in 5 seconds for $0.0173",
                    "Worst-case 5 pages/cell costs ~$0.0026/cell vs $0.005-$0.0076 credit revenue",
                    "Keenable dropped Otter.ai's free tier card (12,999 chars) while context.dev kept it (15,086 chars)",
                ],
                "content": (
                    "Coding agents still add RAG chunking by default like it is 2024.\n\n"
                    "This week I asked Claude why it had added chunking I never asked for.\n\n"
                    "My structured-research tool kept returning \"unknown\" on pricing pages where the answer was sitting in plain sight. "
                    "Instead of tuning chunk overlap, I ripped chunking out and fed whole pages straight into Haiku.\n\n"
                    "On a 30-cell pricing table:\n"
                    "- 33 pages read in 5 seconds for $0.0173 total (~$0.0006/cell)\n"
                    "- Worst-case 5 fresh pages per cell is ~$0.0026, safely below unit revenue\n\n"
                    "One cell still returned \"unknown\": Otter's free plan. The model never saw it because my web parser silently stripped the free-tier card. "
                    "Swapping scrapers flipped the cell to \"yes\" in 2 seconds for $0.0007.\n\n"
                    "Before debugging prompts or embeddings, check whether the page ever reached the model intact."
                ),
                "thread_posts": [],
                "media_idea": "Screenshot of Otter.ai pricing page next to the empty parsed output",
                "privacy_note": "Public-safe",
                "status": "draft",
            },
        ],
        "skipped_candidates": [
            {
                "facture_id": "Q2",
                "reason": "Good engineering hygiene, but overlaps with F2's simpler-than-AI theme.",
            }
        ],
    }


class ValidateDraftsTests(unittest.TestCase):
    def test_clean_batch_passes_without_errors_or_warnings(self) -> None:
        batch = make_clean_batch()
        # Note: D1 uses "our" intentionally to test clean solo-builder rule below; replace with "my" here
        batch["drafts"][0]["content"] = (
            "just realized my Terms of Service literally banned \"building lead or contact lists\" - which is what my product sells.\n\n"
            "copied boilerplate to keep my payment processor happy and banned myself."
        )
        rules = {
            "solo_builder": True,
            "ban_em_dash": True,
            "ban_emojis": True,
            "ban_hashtags": True,
        }
        errors, warnings = vd.validate_batch(batch, rules)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_x_overflow_and_thread_mismatch_are_errors(self) -> None:
        batch = make_clean_batch()
        batch["drafts"][0]["content"] = "a" * 281
        batch["drafts"][1]["content"] = "out of sync with thread_posts"
        errors, _ = vd.validate_batch(batch)
        self.assertTrue(any("281 chars" in e for e in errors))
        self.assertTrue(any("must equal 'thread_posts'" in e for e in errors))

    def test_banned_slop_emojis_emdash_and_local_paths_are_errors(self) -> None:
        batch = make_clean_batch()
        batch["drafts"][0]["content"] = "This is a game changer 🚀 — check /Users/me/secret #ai #agents"
        rules = {
            "solo_builder": False,
            "ban_em_dash": True,
            "ban_emojis": True,
            "ban_hashtags": True,
        }
        errors, _ = vd.validate_batch(batch, rules)
        joined = "\n".join(errors)
        self.assertIn("game changer", joined)
        self.assertIn("banned emoji", joined)
        self.assertIn("em-dash", joined)
        self.assertIn("local filesystem path", joined)
        self.assertIn("hashtag block", joined)

    def test_missing_idea_invalid_metric_and_empty_receipts_are_errors(self) -> None:
        batch = make_clean_batch()
        batch["drafts"][0]["idea"] = "too short"
        batch["drafts"][0]["target_metric"] = "virality"
        batch["drafts"][0]["receipts"] = []
        errors, _ = vd.validate_batch(batch)
        joined = "\n".join(errors)
        self.assertIn("'idea'", joined)
        self.assertIn("invalid target_metric", joined)
        self.assertIn("'receipts'", joined)

    def test_soft_warnings_catch_fold_pronoun_privacy_badge_summary_and_homework(self) -> None:
        batch = make_clean_batch()
        # Solo builder pronoun drift ('our' outside quotes)
        # LinkedIn fold > 210 chars
        batch["drafts"][2]["content"] = (
            "A" * 120 + "\n\n" + "B" * 120 + "\n\n" + "More substance here " * 30
        )
        # Non-exact Public-safe privacy_note
        batch["drafts"][2]["privacy_note"] = "Public-safe (omitted repo URL)"
        # Idea copying facture_title verbatim
        batch["drafts"][2]["idea"] = batch["drafts"][2]["facture_title"]
        # Invented design homework
        batch["drafts"][2]["media_idea"] = "Clean timeline diagram comparing both scrapers"

        rules = {
            "solo_builder": True,
            "ban_em_dash": True,
            "ban_emojis": True,
            "ban_hashtags": True,
        }
        errors, warnings = vd.validate_batch(batch, rules)
        self.assertEqual(errors, [])
        joined = "\n".join(warnings)
        self.assertIn("uses 'we/our/us'", joined)
        self.assertIn("opening 2 lines", joined)
        self.assertIn("orange warning badge", joined)
        self.assertIn("closely mirrors 'facture_title'", joined)
        self.assertIn("design homework", joined)

    def test_quoted_we_does_not_trigger_solo_pronoun_warning(self) -> None:
        batch = make_clean_batch()
        batch["drafts"][0]["content"] = (
            "my user wrote \"we need faster exports\" so I cut query latency in half."
        )
        rules = {
            "solo_builder": True,
            "ban_em_dash": True,
            "ban_emojis": True,
            "ban_hashtags": True,
        }
        errors, warnings = vd.validate_batch(batch, rules)
        self.assertEqual(errors, [])
        self.assertFalse(any("we/our/us" in w for w in warnings))

    def test_cli_render_md_and_post_studio_compatibility(self) -> None:
        batch = make_clean_batch()
        batch["drafts"][0]["content"] = (
            "just realized my Terms of Service banned \"building lead lists\" - which is what my product sells."
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            json_path = tmp_dir / "drafts.json"
            md_path = tmp_dir / "drafts.md"
            studio_path = tmp_dir / "studio.html"
            ctx_path = tmp_dir / "context.md"
            json_path.write_text(json.dumps(batch, indent=2), encoding="utf-8")
            ctx_path.write_text(
                "Solo builder. No em-dash spam. No emojis. No hashtag blocks.",
                encoding="utf-8",
            )

            res = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR_PATH),
                    str(json_path),
                    "--context",
                    str(ctx_path),
                    "--render-md",
                    str(md_path),
                    "--strict",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn("## D1 - X (`single`) | Source: `Q1`", md_text)
            self.assertIn("## Skipped Candidates", md_text)
            self.assertIn("**Target metric:** `laugh_share`", md_text)

            studio_res = subprocess.run(
                [
                    sys.executable,
                    str(STUDIO_SCRIPT),
                    "--input",
                    str(json_path),
                    "--output",
                    str(studio_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(studio_res.returncode, 0, studio_res.stdout + studio_res.stderr)
            self.assertTrue(studio_path.exists())
            self.assertIn("worthshare studio", studio_path.read_text(encoding="utf-8").lower())


if __name__ == "__main__":
    unittest.main()
