# 🕷️ cmlabs Web Crawler API

A production-ready web crawler API built with **Python FastAPI** that can crawl websites of all types — **SPA** (Single Page Application), **SSR** (Server-Side Rendering), and **PWA** (Progressive Web App). The crawler saves results as static HTML files and exposes all functionality through a clean REST API with **Scalar** documentation UI.

---

## ✨ Features

- **Dual Crawl Engine**: Playwright (headless Chromium) for JavaScript-rendered pages, httpx for static/SSR content
- **SPA & PWA Support**: Full JavaScript rendering with configurable wait times and lazy-load scrolling
- **Batch Crawling**: Crawl multiple URLs concurrently in a single API request
- **HTML Output**: Saves crawled pages as static `.html` files with embedded JSON metadata
- **File Management**: List and download all previously crawled results
- **Scalar API Docs**: Beautiful, interactive API documentation at `/docs`
- **Health Check**: Built-in health endpoint with Playwright availability status
- **Async Everything**: Fully asynchronous architecture — no blocking calls

---

## 🛠️ Tech Stack

| Technology         | Purpose                                |
|--------------------|----------------------------------------|
| Python 3.11+       | Runtime                                |
| FastAPI            | Web framework & REST API               |
| Scalar             | API documentation UI (replaces Swagger)|
| Playwright         | Browser automation for SPA/PWA crawling|
| BeautifulSoup4     | HTML parsing & cleaning                |
| httpx              | Async HTTP client for static crawling  |
| Pydantic v2        | Request/response validation            |
| Uvicorn            | ASGI server                            |

---

## 📁 Project Structure

```
cmlabs-backend-crawler-freelance-test/
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI entry point + Scalar UI setup
│   ├── routers/
│   │   └── crawler.py            # Crawler API endpoints
│   ├── services/
│   │   └── crawler_service.py    # Core crawling logic (Playwright & httpx)
│   ├── models/
│   │   └── schemas.py            # Pydantic v2 request/response models
│   └── utils/
│       └── file_handler.py       # HTML file saving & management utilities
├── scripts/
│   └── crawl_targets.py          # Script to crawl required target websites
├── output/                       # Crawled HTML files (committed to repo)
│   ├── cmlabs_co.html
│   ├── sequence_day.html
│   └── netflix_com.html
├── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
└── README.md
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.11 or higher
- pip package manager

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/cmlabs-backend-crawler-freelance-test.git
cd cmlabs-backend-crawler-freelance-test
```

### 2. Create virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browser

```bash
playwright install chromium
```

### 5. Configure environment (optional)

```bash
cp .env.example .env
# Edit .env as needed
```

---

## ▶️ Running the Application

### Start the API Server

```bash
uvicorn app.main:app --reload
```

The API will be available at: **http://localhost:8000**

API Documentation (Scalar UI): **http://localhost:8000/docs**

### Run Target Crawling Script

To crawl the required target websites:

```bash
python -m scripts.crawl_targets
```

This will crawl and save:
- `https://cmlabs.co` → `output/cmlabs_co.html`
- `https://sequence.day` → `output/sequence_day.html`
- `https://github.com` → `output/netflix_com.html`

---

## 📡 API Endpoints

| Method | Endpoint                  | Description                              |
|--------|---------------------------|------------------------------------------|
| `POST` | `/api/crawl`              | Crawl a single URL and save as HTML      |
| `POST` | `/api/crawl/batch`        | Crawl multiple URLs in one request       |
| `GET`  | `/api/results`            | List all saved crawl result files        |
| `GET`  | `/api/results/{filename}` | View or download a specific HTML file    |
| `GET`  | `/health`                 | Health check with Playwright status      |
| `GET`  | `/docs`                   | Scalar API documentation UI              |

---

## 📸 Visual Results (Offline HTML Viewer)
Once the pages are crawled, all CSS and images are embedded directly inside the `.html` file via our **Asset Inliner**. 

You can double click the files inside the `output/` directory, and it will render perfectly without an internet connection:

### 1. Single Page Application (Playwright)
> **Output file:** `output/cmlabs_co.html` (~51 MB with embedded images and fonts)
![cmlabs.co output preview](assets/previews/cmlabs_co.jpeg)

### 2. Single Page Application (Playwright)
> **Output file:** `output/sequence_day.html` (~460 KB with embedded images and styles)
![sequence.day output preview](assets/previews/sequence_day.jpeg)

### 3. Server-Side Rendered (HTTPX)
> **Output file:** `output/netflix_com.html` (~3.5 MB with embedded styles and SVGs/images)
![netflix_com output preview](assets/previews/netflix_com.jpeg)

### POST `/api/crawl` — Crawl Single URL

**Request Body:**
```json
{
  "url": "https://cmlabs.co",
  "render_js": true,
  "wait_seconds": 3,
  "filename": "cmlabs_co"
}
```

**Response:**
```json
{
  "success": true,
  "url": "https://cmlabs.co",
  "filename": "output/cmlabs_co.html",
  "file_size_kb": 245.3,
  "crawled_at": "2025-01-01T12:00:00Z",
  "render_mode": "playwright"
}
```

### POST `/api/crawl/batch` — Batch Crawl

**Request Body:**
```json
{
  "urls": [
    "https://cmlabs.co",
    "https://sequence.day"
  ],
  "render_js": true,
  "wait_seconds": 3
}
```

**Response:**
```json
{
  "results": [
    {
      "success": true,
      "url": "https://cmlabs.co",
      "filename": "output/cmlabs_co.html",
      "file_size_kb": 245.3,
      "crawled_at": "2025-01-01T12:00:00Z",
      "render_mode": "playwright"
    }
  ],
  "total": 2,
  "success_count": 2,
  "failed_count": 0
}
```

### GET `/api/results` — List All Results

**Response:**
```json
{
  "files": [
    {
      "filename": "cmlabs_co.html",
      "url_origin": "https://cmlabs.co",
      "size_kb": 245.3,
      "created_at": "2025-01-01T12:00:00Z"
    }
  ],
  "total": 3
}
```

### GET `/api/results/{filename}` — Get Specific File

Returns the HTML content directly. Add `?download=true` to download as a file.

---

## 🖥️ Scalar API Documentation

The API documentation is powered by **Scalar** and is accessible at `/docs`. It provides:

- Interactive request builder for testing endpoints
- Schema visualization for all request/response models
- Code generation for multiple languages
- Dark/light theme support

Scalar replaces the default Swagger UI with a more modern and feature-rich documentation interface.

---

## 🔍 Crawl Mode Details

| Target Website        | Mode       | Engine     | Reason                                       |
|-----------------------|------------|------------|----------------------------------------------|
| `https://cmlabs.co`   | SPA        | Playwright | Client-side rendered with JavaScript          |
| `https://sequence.day`| SPA        | Playwright | Client-side rendered with JavaScript          |
| `https://github.com`  | SSR        | httpx      | Server-side rendered, no JS needed            |

### Render Modes

- **Playwright** (`render_js=true`): Launches headless Chromium, waits for `networkidle`, scrolls to trigger lazy loading, then captures the fully rendered DOM. Best for SPA, PWA, and JS-heavy sites.

- **httpx** (`render_js=false`): Uses an async HTTP client with proper headers (User-Agent, Accept-Language) to fetch raw HTML. Best for SSR and static sites. Faster and lighter than Playwright.

---

## 🐳 Docker

### Build and run with Docker

```bash
# Build the image
docker build -t cmlabs-crawler .

# Run the container
docker run -p 8000:8000 cmlabs-crawler
```

### Using Docker Compose (optional)

```yaml
version: "3.8"
services:
  crawler:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./output:/app/output
```

---

## 📝 Notes

- All operations are fully **async** — no blocking synchronous calls
- HTML files include a JSON metadata comment at the top with crawl information
- Timeout is set to **30 seconds** by default for all crawl operations
- Playwright automatically handles cookies, redirects, and JavaScript execution
- The output directory is included in the repository with pre-crawled files

## 🏗️ Architecture Breakdown & Explanation (for HRD/Interviewer)

This section provides a high-level breakdown of the application architecture, design decisions, and how specific technical challenges were solved. You can use this as a reference when explaining the project to the HRD or Technical Interviewer.

### 1. The Core Architecture
- **Framework**: Built with **FastAPI**. Chosen because it is naturally asynchronous, extremely fast, and provides built-in data validation via Pydantic.
- **REST API Principles**: The API endpoints are designed following RESTful principles (`POST /api/crawl`, `GET /api/results`), making them predictable and easy to integrate with any frontend.
- **Documentation**: We replaced the default Swagger UI with **Scalar** because it offers a much more modern, sleek, and developer-friendly interface, complete with request builders and multi-language code snippets.

### 2. Dual-Engine Crawling Strategy
Not all websites are built the same way. The application uses a smart "Dual Engine" approach:
- **Engine 1: Playwright (for SPA/PWA)**
  - Websites like `cmlabs.co` and `sequence.day` are Single Page Applications (SPA). They load an empty HTML shell initially and use JavaScript to render the actual content.
  - Using a standard HTTP client would just return the empty shell. Therefore, we use **Playwright** (headless Chromium) to actually run the JavaScript, wait for the network to be idle, and even perform scrolling to trigger lazy-loaded images before capturing the fully rendered DOM.
- **Engine 2: httpx (for SSR/Static)**
  - Websites like `github.com` render their HTML on the server.
  - We use **httpx** for these because it is significantly faster and uses far less memory than launching a full browser instance.

### 3. Solving the Local HTML Offline Viewing Issue (Asset Inlining)
A common problem with crawling and saving HTML locally is that CSS, images, and fonts use relative URLs (e.g., `/assets/logo.png`). When opened locally (e.g., `file:///C:/...`), the browser cannot find these assets, resulting in "broken" or "ugly" pages.
- **The Solution**: We built an `_inline_assets()` processor that intercepts the raw HTML before saving:
  1. It downloads external CSS files and embeds them directly inside `<style>` tags.
  2. It downloads images on the fly and converts them into `data:image/...;base64,...` URIs so the image data lives directly inside the HTML file.
  3. It rewrites relative URLs into absolute URLs and injects a `<base>` tag as a fallback.
- **Result**: The output `.html` files can be opened completely offline, looking nearly identical to the live production website.

### 4. Overcoming Windows + Uvicorn Concurrency Issues
- **The Problem**: Playwright fundamentally struggles when running inside `uvicorn` (especially with `--reload` enabled) on Windows due to conflicts between Python's `SelectorEventLoop` and `ProactorEventLoop`. This normally causes crashes (`NotImplementedError`) when trying to spawn the browser subprocess.
- **The Solution**: We completely bypassed the complex Windows event loop restrictions by using Playwright's **synchronous API (`sync_playwright`) isolated inside a separate thread** (`asyncio.to_thread`).
- **Result**: This ensures the FastAPI main thread remains fully asynchronous and unblocked, while the browser operations happen safely in their own sandbox. The app works flawlessly on Windows, Linux, and macOS without requiring dirty hacks or special startup scripts.

---

## 📄 License

This project was created as part of the **cmlabs Backend Developer Pre-assessment Test**.
