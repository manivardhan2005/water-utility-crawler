import asyncio
from playwright.async_api import async_playwright
import crawler_config
import json
import os
from urllib.parse import urlparse, urljoin

OUTPUT_FILE = 'output/prince_william_water_urls.json'

async def crawl_pww():
    os.makedirs('output', exist_ok=True)
    
    config = crawler_config.TARGETS['prince_william_water']
    start_url = config['url']
    allowed_domain = config['allowed_domains'][0]
    
    visited = set()
    queue = [start_url]
    results = []
    
    async with async_playwright() as p:
        # Launch browser with specific flags to look "human"
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York'
        )
        
        # Add headers
        await context.set_extra_http_headers({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Upgrade-Insecure-Requests': '1'
        })
        
        page = await context.new_page()
        
        while queue:
            url = queue.pop(0)
            if url in visited:
                continue
            
            try:
                print(f"Crawling: {url}")
                response = await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Check status
                if response.status >= 400:
                    print(f"Error {response.status} at {url}")
                    visited.add(url)
                    continue

                visited.add(url)
                
                # Extract data
                title = await page.title()
                results.append({
                    'url': url,
                    'title': title,
                    'domain': 'prince_william_water'
                })
                
                # Extract links
                links = await page.eval_on_selector_all("a[href]", "elements => elements.map(e => e.href)")
                
                for link in links:
                    # Clean and normalize
                    parsed = urlparse(link)
                    # Basic filtering for scope
                    if allowed_domain in parsed.netloc:
                         # Remove fragments
                        clean_link = link.split('#')[0]
                        if clean_link not in visited and clean_link not in queue:
                             # Extension filter (optional, to avoid downloading PDFs in this loop if we only want HTML)
                            if not clean_link.lower().endswith(('.pdf', '.jpg', '.png', '.zip')):
                                 queue.append(clean_link)
            
            except Exception as e:
                print(f"Failed to crawl {url}: {e}")
                visited.add(url)
            
            # Be polite
            await asyncio.sleep(crawler_config.STANDARD_DELAY)
            
            # limit for safety in this demo - increasing for production
            if len(visited) > 10000:
                print("Safety limit reached.")
                break

        await browser.close()
        
        # Save results
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=4)
            
        print(f"Finished. Scraped {len(results)} URLs.")

if __name__ == "__main__":
    asyncio.run(crawl_pww())
