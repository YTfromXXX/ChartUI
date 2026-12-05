"""cure_oracle/note_poster.py — note.com Playwright auto-poster.

Requires:
  - NOTE_SESSION_COOKIE env var  (_note_session_v5 session cookie)
  - Playwright installed (playwright install chromium already done in env)

Usage:
  from cure_oracle.note_poster import post_note_article
  url = asyncio.run(post_note_article(title="...", markdown_body="..."))
"""
from __future__ import annotations

import asyncio
import os
import re
import textwrap
from dataclasses import dataclass
from typing import Literal

NOTE_SESSION_COOKIE_VAR: str = "NOTE_SESSION_COOKIE"
NOTE_SESSION_COOKIE_NAME: str = "_note_session_v5"
NOTE_DOMAIN: str = ".note.com"
NOTE_COMPOSE_URL: str = "https://note.com/notes/new"
NOTE_LOGIN_URL: str = "https://note.com/login"

HEADLESS: bool = True
CHROMIUM_EXEC: str = "/opt/pw-browsers/chromium"


@dataclass
class PostResult:
    status: Literal["published", "draft_saved", "auth_expired", "error"]
    url: str | None = None
    message: str = ""


def _get_session_cookie() -> str:
    value = os.environ.get(NOTE_SESSION_COOKIE_VAR, "").strip()
    if not value:
        raise EnvironmentError(
            f"env var {NOTE_SESSION_COOKIE_VAR} is not set — "
            "add it in Environment Settings → Variables"
        )
    # strip accidental ["..."] or ("...") wrappers copied from docs
    value = re.sub(r'^[\[("\']+|[\])"\']+$', "", value)
    return value


async def post_note_article(
    title: str,
    markdown_body: str,
    *,
    publish: bool = False,
    timeout_ms: int = 30_000,
) -> PostResult:
    """Post (or draft-save) a note.com article via Playwright.

    Args:
        title: Article headline.
        markdown_body: Markdown text. note.com editor accepts pasted markdown.
        publish: If True, click the publish button. If False, save as draft only.
        timeout_ms: Playwright navigation timeout.

    Returns:
        PostResult with status and URL.
    """
    try:
        session_cookie = _get_session_cookie()
    except EnvironmentError as exc:
        return PostResult(status="error", message=str(exc))

    try:
        from playwright.async_api import async_playwright  # type: ignore
    except ImportError:
        return PostResult(
            status="error",
            message="playwright not installed — run: pip install playwright",
        )

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=HEADLESS,
            executable_path=CHROMIUM_EXEC,
            args=["--no-sandbox"],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="ja-JP",
        )

        await context.add_cookies([
            {
                "name": NOTE_SESSION_COOKIE_NAME,
                "value": session_cookie,
                "domain": NOTE_DOMAIN,
                "path": "/",
                "secure": True,
                "httpOnly": True,
                "sameSite": "Lax",
            }
        ])

        page = await context.new_page()

        try:
            await page.goto(NOTE_COMPOSE_URL, timeout=timeout_ms, wait_until="domcontentloaded")
            await page.wait_for_timeout(2000)

            # Check if redirected to login (cookie expired)
            current = page.url
            if "login" in current or "signin" in current:
                await browser.close()
                return PostResult(
                    status="auth_expired",
                    message=(
                        "Session cookie expired — please log in to note.com, "
                        f"copy a fresh {NOTE_SESSION_COOKIE_NAME} cookie, "
                        f"and update {NOTE_SESSION_COOKIE_VAR} in Environment Settings"
                    ),
                )

            # ── Title ──────────────────────────────────────────
            # note.com title field: contenteditable div or textarea
            title_sel = 'div[data-placeholder="タイトル"], textarea[placeholder*="タイトル"], [class*="title"] [contenteditable]'
            title_el = page.locator(title_sel).first
            await title_el.wait_for(state="visible", timeout=timeout_ms)
            await title_el.click()
            await title_el.fill(title)

            # ── Body ───────────────────────────────────────────
            # note.com body: contenteditable ProseMirror editor
            body_sel = '.ProseMirror, div[contenteditable="true"][class*="note"], [data-testid*="editor"]'
            body_el = page.locator(body_sel).first
            await body_el.wait_for(state="visible", timeout=timeout_ms)
            await body_el.click()

            # Paste markdown line by line (note.com converts markdown headings/bold)
            for line in markdown_body.splitlines():
                await page.keyboard.type(line)
                await page.keyboard.press("Enter")
            await page.wait_for_timeout(500)

            # ── Save / Publish ─────────────────────────────────
            if publish:
                # Click the publish button (公開する / 投稿する)
                pub_sel = 'button:has-text("投稿"), button:has-text("公開"), [data-testid*="publish"]'
                pub_btn = page.locator(pub_sel).first
                await pub_btn.wait_for(state="visible", timeout=timeout_ms)
                await pub_btn.click()
                await page.wait_for_timeout(2000)

                # Confirm in modal if present
                confirm_sel = 'button:has-text("公開する"), button:has-text("投稿する")'
                confirm_btn = page.locator(confirm_sel).first
                if await confirm_btn.count() > 0:
                    await confirm_btn.click()
                    await page.wait_for_timeout(3000)

                published_url = page.url if "note.com" in page.url else None
                await browser.close()
                return PostResult(
                    status="published",
                    url=published_url,
                    message="Article published to note.com",
                )
            else:
                # Save draft (Ctrl+S or draft save button)
                await page.keyboard.press("Control+s")
                await page.wait_for_timeout(2000)
                draft_url = page.url if "note.com" in page.url else None
                await browser.close()
                return PostResult(
                    status="draft_saved",
                    url=draft_url,
                    message="Draft saved to note.com",
                )

        except Exception as exc:
            await browser.close()
            return PostResult(status="error", message=str(exc))


def post_article_sync(
    title: str,
    markdown_body: str,
    *,
    publish: bool = False,
) -> PostResult:
    """Synchronous wrapper around post_note_article for use in scheduled tasks."""
    return asyncio.run(post_note_article(title, markdown_body, publish=publish))


def post_from_markdown_file(path: str, *, publish: bool = False) -> PostResult:
    """Read a markdown draft file and post it to note.com.

    The first H1 heading is used as the title; the rest as the body.
    YAML front-matter (---) blocks are stripped before posting.
    """
    content = open(path, encoding="utf-8").read()

    # Strip YAML front-matter
    content = re.sub(r"^---.*?---\s*", "", content, flags=re.DOTALL)
    # Strip HTML comments (<!-- ... -->)
    content = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL).strip()

    # Extract title from first # heading
    title_match = re.search(r"^#{1,2}\s+(.+)$", content, re.MULTILINE)
    if title_match:
        title = title_match.group(1).strip()
        # Remove that heading line from body
        body = content[title_match.end():].strip()
    else:
        title = os.path.basename(path).replace(".md", "").replace("_", " ")
        body = content

    return post_article_sync(title, body, publish=publish)
