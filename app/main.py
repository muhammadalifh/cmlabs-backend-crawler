"""
cmlabs Web Crawler API — FastAPI Application Entry Point

A production-ready web crawler API capable of crawling SPA, SSR, and PWA websites.
Uses Playwright for JavaScript rendering and httpx for static content.
Saves results as HTML files and exposes functionality through REST API.
"""

import sys
import asyncio

# WAJIB untuk Windows agar Playwright bisa jalan via uvicorn
# Windows menggunakan SelectorEventLoop secara default, tapi Playwright
# butuh ProactorEventLoop untuk bisa spawn subprocess.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from scalar_fastapi import get_scalar_api_reference

from app.models.schemas import HealthResponse
from app.routers.crawler import router as crawler_router

# ─── Logging Configuration ──────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ─── Application Lifespan ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("🚀 Starting cmlabs Web Crawler API")

    # Check Playwright availability
    pw_available = await _check_playwright_available()
    app.state.playwright_available = pw_available

    if pw_available:
        logger.info("✅ Playwright (Chromium) is available")
    else:
        logger.warning(
            "⚠️  Playwright is NOT available. "
            "Run 'playwright install chromium' to enable JS rendering."
        )

    logger.info("✅ API is ready to serve requests")
    yield
    logger.info("👋 Shutting down cmlabs Web Crawler API")


def _check_pw_sync() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        return True
    except Exception:
        return False


async def _check_playwright_available() -> bool:
    """Check if Playwright and Chromium browser are available."""
    # Run Playwright in a separate thread to avoid Windows ProactorEventLoop issues with uvicorn
    return await asyncio.to_thread(_check_pw_sync)


# ─── FastAPI App ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="cmlabs Web Crawler API",
    description=(
        "A production-ready web crawler API capable of crawling SPA (Single Page Application), "
        "SSR (Server-Side Rendering), and PWA (Progressive Web App) websites.\n\n"
        "### Features\n"
        "- **Dual Crawl Modes**: Playwright (headless Chromium) for JS-rendered pages, "
        "httpx for static/SSR pages\n"
        "- **Batch Crawling**: Crawl multiple URLs concurrently in a single request\n"
        "- **HTML Output**: Saves crawled pages as static HTML files with metadata\n"
        "- **Asset Inlining**: CSS, images, and fonts are inlined for offline viewing\n"
        "- **File Management**: List and download previously crawled files\n\n"
        "### Crawl Modes\n"
        "| Mode | Engine | Best For |\n"
        "|------|--------|----------|\n"
        "| `render_js=true` | Playwright (Chromium) | SPA, PWA, JS-heavy sites |\n"
        "| `render_js=false` | httpx | SSR, static HTML sites |\n"
    ),
    version="1.1.0",
    docs_url=None,  # Disable default Swagger UI
    redoc_url=None,  # Disable default ReDoc
    lifespan=lifespan,
)

# ─── CORS Middleware ─────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register Routers ───────────────────────────────────────────────────────────

app.include_router(crawler_router, prefix="/api")


# ─── Scalar API Documentation ───────────────────────────────────────────────────

@app.get("/docs", include_in_schema=False)
async def scalar_docs():
    """Serve Scalar API documentation UI."""
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title="cmlabs Web Crawler API",
    )


# ─── Health Check ────────────────────────────────────────────────────────────────

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check",
    description="Check if the API service is running and Playwright is available.",
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint to verify the API is operational.
    Also reports whether Playwright browser automation is available.
    """
    pw_available = getattr(app.state, "playwright_available", False)

    return HealthResponse(
        status="healthy",
        service="cmlabs Web Crawler API",
        version="1.1.0",
        timestamp=datetime.now(timezone.utc),
        playwright_available=pw_available,
    )


# ─── Root Redirect ──────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to API documentation."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/docs")
