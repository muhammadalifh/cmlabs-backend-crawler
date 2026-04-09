"""
Script to crawl the required target websites and save the HTML output.

Targets:
  1. https://cmlabs.co        → output/cmlabs_co.html       (SPA — Playwright)
  2. https://sequence.day     → output/sequence_day.html     (SPA — Playwright)
  3. https://netflix.com       → output/netflix_com.html       (SSR — httpx)

Usage:
    python -m scripts.crawl_targets
"""

import asyncio
import logging
import sys

# Ensure project root is in path
sys.path.insert(0, ".")

from app.services.crawler_service import crawl_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# Target websites to crawl
TARGETS = [
    {
        "url": "https://cmlabs.co",
        "render_js": True,
        "wait_seconds": 5,
        "filename": "cmlabs_co",
        "description": "cmlabs.co (SPA — Playwright)",
    },
    {
        "url": "https://sequence.day",
        "render_js": True,
        "wait_seconds": 5,
        "filename": "sequence_day",
        "description": "sequence.day (SPA — Playwright)",
    },
    {
        "url": "https://netflix.com",
        "render_js": True,
        "wait_seconds": 5,
        "filename": "netflix_com",
        "description": "netflix.com (SSR — httpx)",
    },
]


async def main():
    logger.info("=" * 60)
    logger.info("  cmlabs Web Crawler — Target Sites Crawling")
    logger.info("=" * 60)

    results = []

    for target in TARGETS:
        logger.info(f"\n🔄 Crawling: {target['description']}")
        logger.info(f"   URL: {target['url']}")
        logger.info(f"   Mode: {'Playwright' if target['render_js'] else 'httpx'}")

        result = await crawl_url(
            url=target["url"],
            render_js=target["render_js"],
            wait_seconds=target["wait_seconds"],
            filename=target["filename"],
        )

        if result.success:
            logger.info(f"   ✅ Success → {result.filename} ({result.file_size_kb} KB)")
        else:
            logger.error(f"   ❌ Failed: {result.error}")

        results.append(result)

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("  CRAWL SUMMARY")
    logger.info("=" * 60)

    success_count = sum(1 for r in results if r.success)
    failed_count = len(results) - success_count

    for result in results:
        status = "✅" if result.success else "❌"
        size = f"{result.file_size_kb} KB" if result.file_size_kb else "N/A"
        logger.info(f"  {status} {result.url} → {result.filename or 'N/A'} ({size})")

    logger.info(f"\n  Total: {len(results)} | Success: {success_count} | Failed: {failed_count}")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
