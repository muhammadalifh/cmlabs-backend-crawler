import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

async def take_screenshots():
    output_dir = Path('output')
    assets_dir = Path('assets/previews')
    assets_dir.mkdir(parents=True, exist_ok=True)
    
    html_files = list(output_dir.glob('*.html'))
    
    if not html_files:
        print("No HTML files found in output directory.")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()
        
        for html_file in html_files:
            file_url = f"file:///{html_file.absolute()}".replace('\\', '/')
            try:
                print(f"Taking screenshot of {html_file.name}...")
                await page.goto(file_url, wait_until='networkidle')
                # Wait a bit just in case we have animations or embedded fonts
                await page.wait_for_timeout(2000)
                
                screenshot_path = assets_dir / f"{html_file.stem}.jpeg"
                # Use JPEG for smaller file size since it's just for README preview
                await page.screenshot(path=str(screenshot_path), type='jpeg', quality=80, full_page=False)
                print(f"Saved: {screenshot_path}")
            except Exception as e:
                print(f"Error capturing {html_file.name}: {e}")
                
        await browser.close()
        
if __name__ == "__main__":
    asyncio.run(take_screenshots())    
