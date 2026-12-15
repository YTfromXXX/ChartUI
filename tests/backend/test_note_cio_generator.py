"""Tests for cure_oracle/note_cio_generator.py."""
from __future__ import annotations

import datetime
import pytest


@pytest.fixture(autouse=True)
def _patch_tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", "test-token-operator:OPERATOR")


# ── unit: generate_cio_article ────────────────────────────────────────────────

class TestGenerateCIOArticle:
    def test_returns_cio_generated_article(self):
        from cure_oracle.note_cio_generator import generate_cio_article, CIOGeneratedArticle
        result = generate_cio_article(
            post_date=datetime.date(2026, 12, 1),
            cycle_index=0,
            post_number=1,
            current_rev="r57",
        )
        assert isinstance(result, CIOGeneratedArticle)
        assert result.filename.startswith("2026-12-01")
        assert "cio_series" in result.filename
        assert "evening01" in result.filename

    def test_markdown_contains_cio_header(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "永遠空間 MENTE C.I.O" in result.markdown
        assert "ゲーム解説" in result.markdown

    def test_markdown_contains_fiku_shape(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1), cycle_index=0)
        # slot month_start → FIKU CIRCLE
        assert "CIRCLE" in result.markdown

    def test_slot_rotation_mid_month(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 15), cycle_index=0)
        # slot month_mid → FIKU CROSS
        assert "CROSS" in result.markdown

    def test_slot_rotation_cycle_b(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result_start_b = generate_cio_article(
            post_date=datetime.date(2026, 12, 1), cycle_index=1
        )
        # cycle_index=1 + day=1 → month_start_b → TRIANGLE
        assert "TRIANGLE" in result_start_b.markdown

    def test_markdown_contains_security_roadmap(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "HMAC-SHA1" in result.markdown
        assert "ZKP" in result.markdown
        assert "格子暗号" in result.markdown
        assert "QKD" in result.markdown

    def test_markdown_contains_morning_bridge(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "朝の問題提起" in result.markdown or "今朝の" in result.markdown

    def test_markdown_contains_mente_meter(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "MENTEメーター" in result.markdown
        assert "φ×√2" in result.markdown

    def test_markdown_contains_dual_channel_footer(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "デュアルチャンネル" in result.markdown
        assert "17:45 JST" in result.markdown

    def test_metadata_fields(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(
            post_date=datetime.date(2026, 12, 1),
            post_number=3,
            current_rev="r57",
        )
        m = result.metadata
        assert m.date == "2026-12-01"
        assert m.cure_ref == "r57"
        assert m.post_number == 3
        assert len(m.article_id) == 10
        assert len(m.checksum) == 8

    def test_amagi_params_in_markdown(self):
        from cure_oracle.note_cio_generator import generate_cio_article
        result = generate_cio_article(post_date=datetime.date(2026, 12, 1))
        assert "820" in result.markdown
        assert "0.820" in result.markdown
        assert "天城" in result.markdown

    def test_all_four_slots_produce_different_fiku(self):
        from cure_oracle.note_cio_generator import generate_cio_article, _FIKU_BY_SLOT
        shapes = set()
        for ci in range(2):
            for day in [1, 15]:
                r = generate_cio_article(
                    post_date=datetime.date(2026, 12, day),
                    cycle_index=ci,
                )
                shapes.add(r.metadata.fiku_shape)
        assert shapes == {"CIRCLE", "CROSS", "TRIANGLE", "SPIRAL"}


# ── unit: generate_cio_and_save ───────────────────────────────────────────────

class TestGenerateCIOAndSave:
    def test_saves_file_to_output_dir(self, tmp_path):
        from cure_oracle.note_cio_generator import generate_cio_and_save
        path = generate_cio_and_save(
            output_dir=str(tmp_path),
            post_date=datetime.date(2026, 12, 1),
            post_number=1,
            current_rev="r57",
        )
        assert tmp_path.joinpath(path.split("/")[-1]).exists()

    def test_saved_file_is_utf8_markdown(self, tmp_path):
        from cure_oracle.note_cio_generator import generate_cio_and_save
        path = generate_cio_and_save(
            output_dir=str(tmp_path),
            post_date=datetime.date(2026, 12, 15),
        )
        content = open(path, encoding="utf-8").read()
        assert "永遠空間" in content
        assert "FIKU" in content
