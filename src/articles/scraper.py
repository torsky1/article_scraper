import logging
from urllib.parse import urlparse
import time

import requests
from bs4 import BeautifulSoup
import dateparser
import pytz
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)


def fetch_url(url, timeout=15, use_selenium=True):
    """Fetch URL content with optional JavaScript rendering support."""
    if not use_selenium:
        # Regular HTTP request
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        try:
            resp = requests.get(url, timeout=timeout, headers=headers)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            logger.error(f"Error fetching {url} with requests: {e}")
            raise

    # Use Selenium for JavaScript rendering
    try:
        options = Options()
        options.add_argument("--headless=new")  # Run in headless mode
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        driver.set_page_load_timeout(timeout)
        driver.get(url)

        # Wait for dynamic content to load
        time.sleep(2)

        # Get the rendered page source
        html = driver.page_source
        driver.quit()
        return html
    except Exception as e:
        logger.error(f"Error fetching {url} with Selenium: {e}")
        if "driver" in locals():
            driver.quit()
        raise


def extract_domain(url):
    parsed = urlparse(url)
    return parsed.netloc


def html_to_text(html):
    soup = BeautifulSoup(html, "html.parser")
    # remove scripts and styles
    for s in soup(["script", "style", "noscript"]):
        s.decompose()

    # Try to extract main content from common article containers
    main_candidates = []

    # Check for article-specific elements first
    selectors = [
        "article",
        "main",
        "section",
        ".article-content",
        ".post-content",
        ".entry-content",
        "#article-content",
        "#post-content",
        "[role='main']",
        "[role='article']",
    ]

    for selector in selectors:
        elements = soup.select(selector)
        for el in elements:
            if el and el.get_text(strip=True):
                main_candidates.append(el)

    # If no specific article elements found, try largest text container
    if not main_candidates:
        containers = soup.find_all(["div", "section", "article"])
        if containers:
            # Sort by text length, excluding very short containers
            containers = [c for c in containers if len(c.get_text(strip=True)) > 200]
            if containers:
                containers.sort(key=lambda x: len(x.get_text(strip=True)), reverse=True)
                main_candidates.append(containers[0])

    # Fallback: use body if no good candidates found
    if not main_candidates and soup.body:
        main_candidates.append(soup.body)

    # Process the best candidate
    if main_candidates:
        # Take the longest content if multiple candidates
        main_candidates.sort(key=lambda x: len(x.get_text(strip=True)), reverse=True)
        main_content = main_candidates[0]

        # Remove common non-article elements
        for el in main_content.find_all(["nav", "header", "footer", "aside", "form"]):
            el.decompose()

        # Remove social media buttons, comments sections, etc.
        for el in main_content.find_all(
            class_=lambda x: x
            and any(
                word in str(x).lower()
                for word in ["share", "social", "comment", "ad-", "advertisement"]
            )
        ):
            el.decompose()

        # Get text with preserved paragraph structure
        paragraphs = []
        for p in main_content.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6"]):
            text = p.get_text(strip=True)
            if (
                text and len(text) > 30
            ):  # Skip very short paragraphs that might be UI elements
                paragraphs.append(text)

        text = "\n\n".join(paragraphs)
    else:
        text = soup.get_text(separator="\n", strip=True)

    # Clean up whitespace while preserving paragraph breaks
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n\n".join(lines)


def extract_title(soup):
    # Try common places for title
    if soup.title and soup.title.string:
        return soup.title.string.strip()

    h1 = soup.find("h1")
    if h1 and h1.get_text():
        return h1.get_text().strip()

    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og.get("content").strip()

    return ""


def extract_published_date(soup, base_url=None):
    # Try multiple common patterns: meta property, time tags, text like '2 days ago'
    candidates = []

    # meta tags
    for name in (
        "article:published_time",
        "pubdate",
        "publishdate",
        "date",
        "DC.date.issued",
    ):
        m = soup.find("meta", attrs={"property": name}) or soup.find(
            "meta", attrs={"name": name}
        )
        if m and m.get("content"):
            candidates.append(m.get("content"))

    # og:published_time
    m = soup.find("meta", property="og:published_time") or soup.find(
        "meta", property="article:published_time"
    )
    if m and m.get("content"):
        candidates.append(m.get("content"))

    # time tag
    time_tag = soup.find("time")
    if time_tag:
        if time_tag.get("datetime"):
            candidates.append(time_tag.get("datetime"))
        if time_tag.get_text():
            candidates.append(time_tag.get_text())

    # look for elements with class or id containing 'date' or 'time'
    # Defensive: avoid NoneType error if class is missing
    def class_or_time(x):
        if not x:
            return False
        try:
            return "date" in x.lower() or "time" in x.lower()
        except Exception:
            return False

    elems = soup.find_all(attrs={"class": class_or_time})
    for e in elems:
        if e.get("datetime"):
            candidates.append(e.get("datetime"))
        if e.get_text():
            candidates.append(e.get_text())

    # some sites include textual dates in small tags
    smalls = soup.find_all("small")
    for s in smalls:
        if s.get_text():
            candidates.append(s.get_text())

    # as fallback, try meta description for dates
    m = soup.find("meta", attrs={"name": "description"})
    if m and m.get("content"):
        candidates.append(m.get("content"))

    # Clean and try parsing candidates
    for c in candidates:
        if not c:
            continue
        txt = " ".join(c.split())
        try:
            # dateparser can parse things like '2 days ago', 'October 14, 2024'
            dt = dateparser.parse(
                txt, settings={"TIMEZONE": "UTC", "RETURN_AS_TIMEZONE_AWARE": True}
            )
            if dt:
                # normalize to UTC
                dt_utc = dt.astimezone(pytz.UTC)
                return dt_utc
        except Exception:
            continue

    # If nothing found, return None
    return None


def scrape_article(url):
    html = fetch_url(url)
    soup = BeautifulSoup(html, "html.parser")

    title = extract_title(soup) or ""
    text = html_to_text(html)
    domain = extract_domain(url)
    published_at = extract_published_date(soup, base_url=url)

    # If published_at is None, return a sentinel to indicate unknown
    return {
        "source_url": url,
        "source_domain": domain,
        "title": title,
        "html_content": html,
        "text_content": text,
        "published_at": published_at,  # timezone-aware UTC or None
    }
