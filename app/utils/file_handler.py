"""
File handling utilities for saving and managing crawled HTML files.
"""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

OUTPUT_DIR = Path("output")


def sanitize_filename(url: str, custom_name: Optional[str] = None) -> str:
    """
    Generate a sanitized filename from a URL or custom name.

    Args:
        url: The URL to derive a filename from.
        custom_name: Optional custom filename (without extension).

    Returns:
        A sanitized filename ending in .html
    """
    if custom_name:
        # Clean custom name: only keep alphanumeric, underscores, hyphens
        safe = re.sub(r"[^\w\-]", "_", custom_name.strip())
        safe = re.sub(r"_+", "_", safe).strip("_")
        return f"{safe}.html"

    # Remove protocol
    name = re.sub(r"https?://", "", url)
    # Remove www.
    name = re.sub(r"^www\.", "", name)
    # Remove trailing slash
    name = name.rstrip("/")
    # Replace non-alphanumeric with underscores
    name = re.sub(r"[^\w]", "_", name)
    # Collapse multiple underscores
    name = re.sub(r"_+", "_", name).strip("_")

    return f"{name}.html"


async def save_html_file(
    html_content: str,
    filename: str,
    url: str,
    render_mode: str,
) -> dict:
    """
    Save crawled HTML content to a file with metadata.

    Args:
        html_content: The HTML content to save.
        filename: The target filename.
        url: The original URL that was crawled.
        render_mode: The render mode used ('playwright' or 'httpx').

    Returns:
        Dictionary with file information (path, size).
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filepath = OUTPUT_DIR / filename

    # Build metadata comment to inject at the top of the HTML
    metadata = {
        "crawl_metadata": {
            "url": url,
            "render_mode": render_mode,
            "crawled_at": datetime.now(timezone.utc).isoformat(),
            "filename": filename,
        }
    }
    metadata_comment = f"<!-- {json.dumps(metadata)} -->\n"

    full_content = metadata_comment + html_content

    # Write file asynchronously via run_in_executor-like pattern
    # Using synchronous write here wrapped for async compatibility
    filepath.write_text(full_content, encoding="utf-8")

    file_size_kb = round(filepath.stat().st_size / 1024, 2)

    return {
        "filepath": str(filepath),
        "file_size_kb": file_size_kb,
    }


async def list_output_files() -> list[dict]:
    """
    List all HTML files in the output directory with metadata.

    Returns:
        List of file information dictionaries.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []

    for entry in sorted(OUTPUT_DIR.iterdir()):
        if entry.is_file() and entry.suffix == ".html":
            stat = entry.stat()
            size_kb = round(stat.st_size / 1024, 2)
            created_at = datetime.fromtimestamp(
                stat.st_ctime, tz=timezone.utc
            ).isoformat()

            # Try to extract origin URL from metadata comment
            url_origin = _extract_url_from_metadata(entry)

            files.append(
                {
                    "filename": entry.name,
                    "url_origin": url_origin,
                    "size_kb": size_kb,
                    "created_at": created_at,
                }
            )

    return files


async def get_output_file(filename: str) -> Optional[Path]:
    """
    Get the path to a specific output file.

    Args:
        filename: The filename to look up.

    Returns:
        Path to the file if it exists, None otherwise.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Ensure .html extension
    if not filename.endswith(".html"):
        filename = f"{filename}.html"

    filepath = OUTPUT_DIR / filename

    if filepath.is_file():
        return filepath
    return None


def _extract_url_from_metadata(filepath: Path) -> Optional[str]:
    """
    Extract the original URL from the metadata comment in an HTML file.

    Args:
        filepath: Path to the HTML file.

    Returns:
        The original URL or None if not found.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            first_line = f.readline()

        match = re.search(r"<!--\s*(\{.*?\})\s*-->", first_line)
        if match:
            data = json.loads(match.group(1))
            return data.get("crawl_metadata", {}).get("url")
    except (json.JSONDecodeError, OSError):
        pass
    return None
