from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict


def normalize_url(url: str) -> str:
    split_url = urlsplit(url.lower())
    full_path = f"{split_url.netloc}{split_url.path}"
    full_path = full_path.rstrip("/")
    return full_path

def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    h_tag = soup.find("h1") or soup.find("h2")
    return h_tag.get_text(strip=True) if isinstance(h_tag, Tag) else ""

def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    main_tag = soup.find("main")
    p_tag = main_tag.find("p") if isinstance(main_tag, Tag) else None
    if p_tag is None:
        p_tag = soup.find("p")
    return p_tag.get_text(strip=True) if isinstance(p_tag, Tag) else ""

def get_urls_from_html(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    anchors = soup.find_all("a")
    urls = []
    for anchor in anchors:
        if isinstance(anchor, Tag):
            href = anchor.get("href")
            if isinstance(href, str):
                full_url = urljoin(base_url, href)
                urls.append(full_url)
    return urls

def get_images_from_html(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    imgs = soup.find_all("img")
    images = []
    for img in imgs:
        if isinstance(img, Tag):
            src = img.get("src")
            if isinstance(src, str):
                ful_url = urljoin(base_url, src)
                images.append(ful_url)
    return images


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

def extract_page_data(html: str, base_url: str) -> PageData:
    return {
        "url": base_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, base_url),
        "image_urls": get_images_from_html(html, base_url),
    }
