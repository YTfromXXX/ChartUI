"""Tests for cure_oracle/note_poster.py."""
from __future__ import annotations

import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _patch_tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", "test-token-operator:OPERATOR")


@pytest.fixture
def _patch_session_cookie(monkeypatch):
    monkeypatch.setenv("NOTE_SESSION_COOKIE", "deadbeef1234567890abcdef12345678")


@pytest.fixture
def _no_session_cookie(monkeypatch):
    monkeypatch.delenv("NOTE_SESSION_COOKIE", raising=False)


# ── unit: _get_session_cookie ─────────────────────────────────────────────────

class TestGetSessionCookie:
    def test_returns_raw_value(self, monkeypatch):
        monkeypatch.setenv("NOTE_SESSION_COOKIE", "abc123def456abc123def456abc12345")
        from cure_oracle.note_poster import _get_session_cookie
        assert _get_session_cookie() == "abc123def456abc123def456abc12345"

    def test_strips_bracket_wrappers(self, monkeypatch):
        monkeypatch.setenv("NOTE_SESSION_COOKIE", '["abc123def456abc123def456abc123"]')
        from cure_oracle.note_poster import _get_session_cookie
        assert _get_session_cookie() == "abc123def456abc123def456abc123"

    def test_strips_paren_wrappers(self, monkeypatch):
        monkeypatch.setenv("NOTE_SESSION_COOKIE", '("abc123")')
        from cure_oracle.note_poster import _get_session_cookie
        assert _get_session_cookie() == "abc123"

    def test_raises_when_unset(self, _no_session_cookie):
        from cure_oracle.note_poster import _get_session_cookie
        with pytest.raises(EnvironmentError, match="NOTE_SESSION_COOKIE"):
            _get_session_cookie()

    def test_raises_when_empty(self, monkeypatch):
        monkeypatch.setenv("NOTE_SESSION_COOKIE", "")
        from cure_oracle.note_poster import _get_session_cookie
        with pytest.raises(EnvironmentError):
            _get_session_cookie()


# ── unit: post_from_markdown_file ─────────────────────────────────────────────

class TestPostFromMarkdownFile:
    def test_extracts_title_from_h1(self, tmp_path, _patch_session_cookie):
        md = tmp_path / "article.md"
        md.write_text("# My Test Article\n\nBody content here.\n")

        with patch("cure_oracle.note_poster.post_article_sync") as mock_post:
            mock_post.return_value = MagicMock(status="draft_saved", url=None)
            from cure_oracle.note_poster import post_from_markdown_file
            post_from_markdown_file(str(md))
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[0][0] == "My Test Article"
            assert "Body content here." in call_args[0][1]

    def test_strips_yaml_frontmatter(self, tmp_path, _patch_session_cookie):
        md = tmp_path / "article.md"
        md.write_text("---\ntitle: meta\ndate: 2026-12-01\n---\n# Real Title\n\nContent.\n")

        with patch("cure_oracle.note_poster.post_article_sync") as mock_post:
            mock_post.return_value = MagicMock(status="draft_saved", url=None)
            from cure_oracle.note_poster import post_from_markdown_file
            post_from_markdown_file(str(md))
            call_args = mock_post.call_args
            assert call_args[0][0] == "Real Title"
            assert "meta" not in call_args[0][1]

    def test_strips_html_comments(self, tmp_path, _patch_session_cookie):
        md = tmp_path / "article.md"
        md.write_text("<!-- cover note -->\n# Title\n\nBody.\n")

        with patch("cure_oracle.note_poster.post_article_sync") as mock_post:
            mock_post.return_value = MagicMock(status="draft_saved", url=None)
            from cure_oracle.note_poster import post_from_markdown_file
            post_from_markdown_file(str(md))
            call_args = mock_post.call_args
            assert "cover note" not in call_args[0][1]

    def test_fallback_title_from_filename(self, tmp_path, _patch_session_cookie):
        md = tmp_path / "my_article_draft.md"
        md.write_text("No heading here.\nJust body text.\n")

        with patch("cure_oracle.note_poster.post_article_sync") as mock_post:
            mock_post.return_value = MagicMock(status="draft_saved", url=None)
            from cure_oracle.note_poster import post_from_markdown_file
            post_from_markdown_file(str(md))
            call_args = mock_post.call_args
            assert "my article draft" in call_args[0][0]


# ── unit: post_note_article (mocked playwright) ───────────────────────────────

class TestPostNoteArticleMocked:
    @pytest.fixture
    def mock_playwright(self):
        """Fully mock playwright for unit tests."""
        # locator() and keyboard.type/press are sync-callable in Playwright
        mock_locator = MagicMock()
        mock_locator_el = AsyncMock()
        mock_locator_el.count = AsyncMock(return_value=0)
        mock_locator.first = mock_locator_el
        mock_locator.return_value = mock_locator

        mock_keyboard = MagicMock()
        mock_keyboard.type = AsyncMock()
        mock_keyboard.press = AsyncMock()

        mock_page = AsyncMock()
        mock_page.url = "https://note.com/notes/new"
        mock_page.locator = MagicMock(return_value=mock_locator)
        mock_page.keyboard = mock_keyboard

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)

        mock_browser = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        mock_chromium = AsyncMock()
        mock_chromium.launch = AsyncMock(return_value=mock_browser)

        mock_pw_instance = AsyncMock()
        mock_pw_instance.chromium = mock_chromium
        mock_pw_instance.__aenter__ = AsyncMock(return_value=mock_pw_instance)
        mock_pw_instance.__aexit__ = AsyncMock(return_value=False)

        return mock_pw_instance, mock_page, mock_browser

    def test_auth_expired_when_redirected_to_login(self, _patch_session_cookie, mock_playwright):
        import asyncio
        mock_pw_instance, mock_page, mock_browser = mock_playwright
        mock_page.url = "https://note.com/login?next=..."

        with patch("playwright.async_api.async_playwright", return_value=mock_pw_instance):
            async def goto_login(*a, **kw):
                pass
            mock_page.goto = goto_login

            from cure_oracle.note_poster import post_note_article
            result = asyncio.run(post_note_article("Title", "Body"))
            assert result.status == "auth_expired"
            assert "expired" in result.message.lower()

    def test_no_cookie_env_returns_error(self, _no_session_cookie):
        import asyncio
        from cure_oracle.note_poster import post_note_article
        result = asyncio.run(post_note_article("Title", "Body"))
        assert result.status == "error"
        assert "NOTE_SESSION_COOKIE" in result.message

    def test_draft_saved_on_success(self, _patch_session_cookie, mock_playwright):
        import asyncio
        mock_pw_instance, mock_page, _ = mock_playwright
        mock_page.url = "https://note.com/notes/abc123/edit"

        async def goto_compose(*a, **kw):
            pass
        mock_page.goto = goto_compose

        with patch("playwright.async_api.async_playwright", return_value=mock_pw_instance):
            from cure_oracle.note_poster import post_note_article
            result = asyncio.run(post_note_article("Title", "Body text", publish=False))
            assert result.status == "draft_saved"
