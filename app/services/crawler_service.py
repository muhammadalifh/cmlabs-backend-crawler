"""
Core crawling service with support for both Playwright (JS rendering)
and httpx (static HTML) crawling modes.

Includes asset inlining so saved HTML files can be viewed offline
with all CSS, images, and fonts embedded directly.
"""

import asyncio
import base64
import logging
import re
import sys
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.models.schemas import CrawlResult
from app.utils.file_handler import sanitize_filename, save_html_file

logger = logging.getLogger(__name__)

# Ensure Windows uses ProactorEventLoop for Playwright subprocess spawning
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Default settings
DEFAULT_TIMEOUT = 30
DEFAULT_WAIT_SECONDS = 3
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 "
    "cmlabs-crawler/1.0"
)


class CrawlerService:
    """Service for crawling URLs with optional JS rendering and asset inlining."""

    async def crawl(self, url: str, render_js: bool = True, wait_seconds: int = 3) -> str:
        """Crawl URL dan kembalikan HTML dengan semua asset ter-inline."""
        logger.info(f"Crawling {url} with mode: {'playwright' if render_js else 'httpx'}")

        if render_js:
            raw_html = await self._crawl_playwright(url, wait_seconds)
        else:
            raw_html = await self._crawl_httpx(url)

        # Inline semua asset agar HTML bisa dibuka offline
        final_html = await self._inline_assets(raw_html, base_url=url)
        return final_html

    # ------------------------------------------------------------------
    # Playwright engine
    # ------------------------------------------------------------------
    def _run_playwright_sync(self, url: str, wait_seconds: int) -> str:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=DEFAULT_USER_AGENT,
                java_script_enabled=True,
                ignore_https_errors=True,
                locale="en-US",
                timezone_id="UTC",
            )
            page = context.new_page()

            try:
                page.goto(url, wait_until="networkidle", timeout=60_000)
                page.wait_for_timeout(wait_seconds * 1000)

                # Scroll untuk trigger lazy-load
                page.evaluate("""
                    async () => {
                        await new Promise(resolve => {
                            let total = document.body.scrollHeight;
                            let current = 0;
                            const step = 300;
                            const timer = setInterval(() => {
                                window.scrollBy(0, step);
                                current += step;
                                if (current >= total) {
                                    clearInterval(timer);
                                    window.scrollTo(0, 0);
                                    resolve();
                                }
                            }, 100);
                        });
                    }
                """)
                page.wait_for_timeout(1000)

                html = page.content()
                return html

            finally:
                context.close()
                browser.close()

    async def _crawl_playwright(self, url: str, wait_seconds: int) -> str:
        # Menjalankan Playwright di thread terpisah menghindari isu ProactorEventLoop di Windows dengan uvicorn
        return await asyncio.to_thread(self._run_playwright_sync, url, wait_seconds)

    # ------------------------------------------------------------------
    # httpx engine
    # ------------------------------------------------------------------
    async def _crawl_httpx(self, url: str) -> str:
        headers = {
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0",
        }

        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=httpx.Timeout(DEFAULT_TIMEOUT),
            max_redirects=10,
        ) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text

    # ------------------------------------------------------------------
    # Asset inlining — CSS, images, URLs dijadikan inline/absolut
    # ------------------------------------------------------------------
    async def _inline_assets(self, html: str, base_url: str) -> str:
        """
        Inline semua asset eksternal ke dalam HTML:
        - CSS → <style> tag
        - Gambar → base64 data URI
        - URL relatif → absolut
        """
        soup = BeautifulSoup(html, "html.parser")

        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        ) as client:

            # 1. Inline semua <link rel="stylesheet">
            for tag in soup.find_all("link", rel=lambda r: r and "stylesheet" in r):
                href = tag.get("href")
                if not href or href.startswith("data:"):
                    continue
                css_url = urljoin(base_url, href)
                try:
                    resp = await client.get(css_url)
                    if resp.status_code == 200:
                        css_content = self._rewrite_css_urls(resp.text, css_url)
                        new_tag = soup.new_tag("style")
                        new_tag.string = css_content
                        tag.replace_with(new_tag)
                except Exception as e:
                    logger.warning(f"Gagal inline CSS {css_url}: {e}")

            # 2. Inline semua <img src="">
            for tag in soup.find_all("img"):
                src = tag.get("src")
                if not src or src.startswith("data:"):
                    continue
                img_url = urljoin(base_url, src)
                try:
                    resp = await client.get(img_url)
                    if resp.status_code == 200:
                        mime = resp.headers.get("content-type", "image/png").split(";")[0]
                        b64 = base64.b64encode(resp.content).decode()
                        tag["src"] = f"data:{mime};base64,{b64}"
                except Exception as e:
                    logger.warning(f"Gagal inline img {img_url}: {e}")

            # 3. Ubah srcset menjadi absolut (untuk responsive images)
            for tag in soup.find_all(srcset=True):
                parts = []
                for part in tag["srcset"].split(","):
                    part = part.strip()
                    tokens = part.split()
                    if tokens:
                        tokens[0] = urljoin(base_url, tokens[0])
                    parts.append(" ".join(tokens))
                tag["srcset"] = ", ".join(parts)

            # 4. Ubah semua href & action relatif menjadi absolut
            for tag in soup.find_all(href=True):
                tag["href"] = urljoin(base_url, tag["href"])

            for tag in soup.find_all(action=True):
                tag["action"] = urljoin(base_url, tag["action"])

            # 5. Tambahkan <base> tag agar asset yang tersisa tetap resolve ke domain asal
            if not soup.find("base"):
                base_tag = soup.new_tag("base", href=base_url)
                head = soup.find("head")
                if head:
                    head.insert(0, base_tag)

        return str(soup)

    def _rewrite_css_urls(self, css: str, css_base_url: str) -> str:
        """Ubah url() relatif di dalam CSS menjadi absolut."""
        def replacer(match):
            url = match.group(1).strip("'\"")
            if url.startswith("data:") or url.startswith("http"):
                return match.group(0)
            return f"url('{urljoin(css_base_url, url)}')"

        return re.sub(r'url\(([^)]+)\)', replacer, css)


# ─── Module-level convenience functions (backward compat with router/scripts) ──


# Singleton instance
_crawler_service = CrawlerService()


async def crawl_url(
    url: str,
    render_js: bool = True,
    wait_seconds: int = DEFAULT_WAIT_SECONDS,
    filename: Optional[str] = None,
) -> CrawlResult:
    """
    Crawl a single URL and save the result as an HTML file.

    Args:
        url: The URL to crawl.
        render_js: Whether to use Playwright for JS rendering.
        wait_seconds: How long to wait after page load (Playwright only).
        filename: Optional custom filename.

    Returns:
        CrawlResult with crawl status and file info.
    """
    url_str = str(url)
    render_mode = "playwright" if render_js else "httpx"

    try:
        logger.info(f"Crawling {url_str} with mode: {render_mode}")

        # Gunakan CrawlerService yang sudah inline assets
        html_content = await _crawler_service.crawl(
            url=url_str,
            render_js=render_js,
            wait_seconds=wait_seconds,
        )

        # Generate filename
        safe_filename = sanitize_filename(url_str, filename)

        # Save file
        file_info = await save_html_file(
            html_content=html_content,
            filename=safe_filename,
            url=url_str,
            render_mode=render_mode,
        )

        return CrawlResult(
            success=True,
            url=url_str,
            filename=file_info["filepath"],
            file_size_kb=file_info["file_size_kb"],
            crawled_at=datetime.now(timezone.utc),
            render_mode=render_mode,
            error=None,
        )

    except asyncio.TimeoutError:
        error_msg = f"Timeout after {DEFAULT_TIMEOUT}s while crawling {url_str}"
        logger.error(error_msg)
        return CrawlResult(
            success=False,
            url=url_str,
            render_mode=render_mode,
            error=error_msg,
        )
    except Exception as e:
        error_msg = f"Failed to crawl {url_str}: {type(e).__name__}: {str(e)}"
        logger.error(error_msg)
        return CrawlResult(
            success=False,
            url=url_str,
            render_mode=render_mode,
            error=error_msg,
        )


async def crawl_batch(
    urls: list[str],
    render_js: bool = True,
    wait_seconds: int = DEFAULT_WAIT_SECONDS,
) -> list[CrawlResult]:
    """
    Crawl multiple URLs concurrently.

    Args:
        urls: List of URLs to crawl.
        render_js: Whether to use Playwright for JS rendering.
        wait_seconds: How long to wait after page load.

    Returns:
        List of CrawlResult for each URL.
    """
    tasks = [
        crawl_url(url=str(url), render_js=render_js, wait_seconds=wait_seconds)
        for url in urls
    ]
    results = await asyncio.gather(*tasks, return_exceptions=False)
    return list(results)


def _check_pw_sync() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        return True
    except Exception:
        return False


async def check_playwright_available() -> bool:
    """
    Check if Playwright and Chromium browser are available.

    Returns:
        True if Playwright can launch a browser, False otherwise.
    """
    return await asyncio.to_thread(_check_pw_sync)
