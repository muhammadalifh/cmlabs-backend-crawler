"""
API router for crawler endpoints.
"""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.models.schemas import (
    BatchCrawlRequest,
    BatchCrawlResponse,
    CrawlRequest,
    CrawlResult,
    ErrorResponse,
    FileInfo,
    FileListResponse,
)
from app.services.crawler_service import crawl_batch, crawl_url
from app.utils.file_handler import get_output_file, list_output_files

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Crawler"])


@router.post(
    "/crawl",
    response_model=CrawlResult,
    summary="Crawl a single URL",
    description=(
        "Crawl a single URL and save the rendered HTML to the output directory. "
        "Supports both JavaScript-rendered (Playwright) and static (httpx) crawling."
    ),
    responses={
        200: {"description": "Crawl completed successfully"},
        422: {"description": "Validation error in request body"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def crawl_single(request: CrawlRequest) -> CrawlResult:
    """
    Crawl a single URL and save the result as an HTML file.

    - **url**: The target URL to crawl (required)
    - **render_js**: Use Playwright for JS rendering (default: true)
    - **wait_seconds**: Wait time after page load in seconds (default: 3)
    - **filename**: Optional custom filename for the output
    """
    try:
        result = await crawl_url(
            url=str(request.url),
            render_js=request.render_js,
            wait_seconds=request.wait_seconds,
            filename=request.filename,
        )

        if not result.success:
            raise HTTPException(
                status_code=500,
                detail=result.error or "Crawl failed for unknown reason",
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error during crawl: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An unexpected error occurred: {str(e)}",
        )


@router.post(
    "/crawl/batch",
    response_model=BatchCrawlResponse,
    summary="Crawl multiple URLs",
    description=(
        "Crawl multiple URLs concurrently and save all results. "
        "Returns individual results for each URL with success/failure status."
    ),
    responses={
        200: {"description": "Batch crawl completed"},
        422: {"description": "Validation error in request body"},
    },
)
async def crawl_batch_endpoint(request: BatchCrawlRequest) -> BatchCrawlResponse:
    """
    Crawl multiple URLs in a single batch request.

    - **urls**: List of URLs to crawl (max 20)
    - **render_js**: Use Playwright for JS rendering (default: true)
    - **wait_seconds**: Wait time after page load for each URL (default: 3)
    """
    results = await crawl_batch(
        urls=[str(u) for u in request.urls],
        render_js=request.render_js,
        wait_seconds=request.wait_seconds,
    )

    success_count = sum(1 for r in results if r.success)
    failed_count = len(results) - success_count

    return BatchCrawlResponse(
        results=results,
        total=len(results),
        success_count=success_count,
        failed_count=failed_count,
    )


@router.get(
    "/results",
    response_model=FileListResponse,
    summary="List all crawl results",
    description="Retrieve a list of all saved HTML files from previous crawl operations.",
    responses={
        200: {"description": "List of saved files"},
    },
)
async def list_results() -> FileListResponse:
    """
    List all HTML files saved in the output directory with metadata.
    """
    files_data = await list_output_files()
    files = [FileInfo(**f) for f in files_data]

    return FileListResponse(
        files=files,
        total=len(files),
    )


@router.get(
    "/results/{filename}",
    summary="Get a specific crawl result",
    description=(
        "Download or view a specific HTML file by filename. "
        "Use the `download` query parameter to force download."
    ),
    responses={
        200: {"description": "HTML file content"},
        404: {"model": ErrorResponse, "description": "File not found"},
    },
)
async def get_result(filename: str, download: bool = False):
    """
    Retrieve a specific crawl result file.

    - **filename**: Name of the HTML file (with or without .html extension)
    - **download**: If true, returns as a downloadable file
    """
    filepath = await get_output_file(filename)

    if filepath is None:
        raise HTTPException(
            status_code=404,
            detail=f"File '{filename}' not found in output directory",
        )

    if download:
        return FileResponse(
            path=str(filepath),
            filename=filepath.name,
            media_type="text/html",
        )

    # Return as viewable HTML
    content = filepath.read_text(encoding="utf-8")
    return HTMLResponse(content=content)
