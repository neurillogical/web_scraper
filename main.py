import sys
import requests
import asyncio
import aiohttp
from urllib.parse import urlsplit, urljoin, urlparse
from json_report import write_json_report
from crawl import (
    normalize_url,
    get_heading_from_html,
    get_first_paragraph_from_html,
    get_urls_from_html,
    get_images_from_html,
    extract_page_data,
)


class AsyncCrawler:
    def __init__(self, base_url, max_concurrency, max_pages) -> None:
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.page_data = {}
        self.visited = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.session = None
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False
            if len(self.visited) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                return False
            if normalized_url in self.visited:
                return False
            self.visited.add(normalized_url)
            return True

    async def get_html(self, url):
        assert self.session is not None
        async with self.session.get(url, headers={"User-Agent": "BootCrawler/1.0"}) as response:
            if response.status >= 400:
                raise Exception(f"HTTP error: {response.status}")
            if "text/html" not in response.headers.get("content-type", ""):
                raise Exception("content type not text or html")
            return await response.text()

    async def crawl_page(self, current_url=None):
        if self.should_stop:
            return
        if current_url is None:
            current_url = self.base_url
        
        if urlparse(current_url).netloc != self.base_domain:
            return
        
        norm_url = normalize_url(current_url)
        is_new = await self.add_page_visit(norm_url)
        if not is_new:
            return
    
        async with self.semaphore:
            try:
                print(f"Crawling: {current_url}")
                html = await self.get_html(current_url)
                page_info = extract_page_data(html, current_url)
            except Exception as e:
                print(e)
                return

        async with self.lock:
            self.page_data[norm_url] = page_info

        if self.should_stop:
            return

        tasks = []
        for link in page_info["outgoing_links"]:
            task = asyncio.create_task(self.crawl_page(link))
            self.all_tasks.add(task)
            tasks.append(task)
        
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                self.all_tasks.discard(task)

        return

    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data

async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()


async def main():
    if len(sys.argv) < 4:
        print("usage: uv run main.py URL max_concurrency max_pages")
        sys.exit(1)
    elif len(sys.argv) > 4:
        print("too many arguments provided")
        sys.exit(1)

    base_url = sys.argv[1]
    try:
        max_concurrency = int(sys.argv[2])
        max_pages = int(sys.argv[3])
    except ValueError:
        print("max_concurrency and max_pages must be integers")
        sys.exit(1)

    try:
        print(f"starting crawl of: {base_url}")
        result = await crawl_site_async(base_url, max_concurrency, max_pages)
        write_json_report(result)
    except Exception as e:
         print(e)
         sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
