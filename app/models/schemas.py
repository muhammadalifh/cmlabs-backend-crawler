"""
Pydantic v2 models for request/response schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


# ─── Request Schemas ────────────────────────────────────────────────────────────


class CrawlRequest(BaseModel):
    """Schema for single URL crawl request."""

    url: HttpUrl = Field(
        ...,
        description="The URL to crawl",
        examples=["https://cmlabs.co"],
    )
    render_js: bool = Field(
        default=True,
        description="If true, uses Playwright (headless browser) to render JavaScript. "
        "If false, uses httpx for static HTML fetching.",
    )
    wait_seconds: int = Field(
        default=3,
        ge=0,
        le=30,
        description="Seconds to wait after page load (only applies when render_js=true)",
    )
    filename: Optional[str] = Field(
        default=None,
        description="Optional custom filename for the output HTML (without extension). "
        "If not provided, will be auto-generated from the URL.",
        examples=["cmlabs_co"],
    )


class BatchCrawlRequest(BaseModel):
    """Schema for batch URL crawl request."""

    urls: list[HttpUrl] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="List of URLs to crawl (max 20)",
        examples=[["https://cmlabs.co", "https://sequence.day"]],
    )
    render_js: bool = Field(
        default=True,
        description="If true, uses Playwright for all URLs. If false, uses httpx.",
    )
    wait_seconds: int = Field(
        default=3,
        ge=0,
        le=30,
        description="Seconds to wait after page load for each URL",
    )


# ─── Response Schemas ───────────────────────────────────────────────────────────


class CrawlResult(BaseModel):
    """Result of a single crawl operation."""

    success: bool = Field(description="Whether the crawl was successful")
    url: str = Field(description="The original URL that was crawled")
    filename: Optional[str] = Field(
        default=None, description="Path to the saved HTML file"
    )
    file_size_kb: Optional[float] = Field(
        default=None, description="Size of the saved file in KB"
    )
    crawled_at: Optional[datetime] = Field(
        default=None, description="Timestamp when the crawl completed"
    )
    render_mode: Optional[str] = Field(
        default=None,
        description="Render mode used: 'playwright' or 'httpx'",
    )
    error: Optional[str] = Field(
        default=None, description="Error message if crawl failed"
    )


class BatchCrawlResponse(BaseModel):
    """Response for batch crawl operation."""

    results: list[CrawlResult] = Field(description="List of crawl results")
    total: int = Field(description="Total number of URLs processed")
    success_count: int = Field(description="Number of successful crawls")
    failed_count: int = Field(description="Number of failed crawls")


class FileInfo(BaseModel):
    """Information about a saved HTML file."""

    filename: str = Field(description="Name of the HTML file")
    url_origin: Optional[str] = Field(
        default=None, description="Original URL that was crawled"
    )
    size_kb: float = Field(description="File size in KB")
    created_at: str = Field(description="File creation timestamp")


class FileListResponse(BaseModel):
    """Response containing list of all saved files."""

    files: list[FileInfo] = Field(description="List of saved HTML files")
    total: int = Field(description="Total number of files")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(default="healthy", description="Service status")
    service: str = Field(
        default="cmlabs Web Crawler API", description="Service name"
    )
    version: str = Field(default="1.0.0", description="API version")
    timestamp: datetime = Field(description="Current server time")
    playwright_available: bool = Field(
        description="Whether Playwright browser is available"
    )


class ErrorResponse(BaseModel):
    """Standard error response."""

    success: bool = Field(default=False)
    error: str = Field(description="Error message")
    detail: Optional[str] = Field(
        default=None, description="Detailed error information"
    )
