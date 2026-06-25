"""
STEP 1 — Link Collector
=======================
Give it any tutorial index page URL.
It scrapes all article links from that page and saves them to links.json.

Usage:
    python 1_collect_links.py https://www.geeksforgeeks.org/operating-systems/operating-systems/

Output:
    links.json
"""

import requests
from bs4 import BeautifulSoup
import json
import sys
import re
from urllib.parse import urljoin, urlparse

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/",
    "DNT": "1",
}

# Links containing these substrings are likely navigation/noise, not articles
SKIP_PATTERNS = [
    '/quizzes/', '/courses/', '/jobs/', '/practice/', '/interview-experiences/',
    '/company/', '/tag/', '/category/', '/videos/', '/events/', '/contests/',
    'javascript:', 'mailto:', '#', '/login', '/register', '/about', '/contact',
    '/legal', '/privacy', '/advertise', '/campus', '/gfg-corporate',
    '/nation-skill-up', '/problem-of-the-day', '/aptitude', '/puzzles',
]

def is_article_link(href, base_domain):
    """Return True if this looks like a real tutorial/article link."""
    if not href:
        return False
    parsed = urlparse(href)
    # Must be same domain or relative
    if parsed.netloc and parsed.netloc != base_domain:
        return False
    # Skip known noise patterns
    for pat in SKIP_PATTERNS:
        if pat in href:
            return False
    # Must have a meaningful path (not just the homepage)
    path = parsed.path.rstrip('/')
    if not path or path.count('/') < 1:
        return False
    return True

def extract_links(url):
    print(f"Fetching index page: {url}")
    resp = requests.get(url, headers=HEADERS, timeout=20)
    if resp.status_code != 200:
        print(f"ERROR: Got HTTP {resp.status_code}")
        sys.exit(1)

    soup = BeautifulSoup(resp.text, 'html.parser')
    base_domain = urlparse(url).netloc
    index_path  = urlparse(url).path  # e.g. /operating-systems/operating-systems/

    # Try to find a page title
    page_title = (soup.find('h1') or soup.find('title') or soup.find('h2'))
    page_title = page_title.get_text().strip() if page_title else "Tutorial"
    page_title = re.sub(r'\s+', ' ', page_title)[:80]

    # Collect all <a> tags
    seen   = set()
    result = []   # list of {"title": ..., "url": ..., "section": ...}

    # Try to group by section headings (h2/h3 → ol/ul → li → a)
    # Walk through the page top to bottom, tracking the current section
    current_section = "General"
    body = soup.find('main') or soup.find('article') or soup.find('div', id='main') or soup.body

    for el in body.descendants:
        if el.name in ('h2', 'h3', 'h4'):
            txt = el.get_text().strip()
            if txt and len(txt) < 100:
                current_section = re.sub(r'\s+', ' ', txt)

        elif el.name == 'a':
            href = el.get('href', '')
            # Normalise to absolute URL
            href = urljoin(url, href).split('#')[0].rstrip('/')
            if href in seen:
                continue
            if not is_article_link(href, base_domain):
                continue
            # Skip the index page itself
            if urlparse(href).path == index_path.rstrip('/'):
                continue

            link_text = el.get_text().strip()
            link_text = re.sub(r'\s+', ' ', link_text)
            if not link_text or len(link_text) < 3:
                link_text = href.split('/')[-1].replace('-', ' ').title()

            seen.add(href)
            result.append({
                "section": current_section,
                "title":   link_text,
                "url":     href
            })

    return page_title, result

def main():
    if len(sys.argv) < 2:
        print("Usage: python 1_collect_links.py <index-page-url>")
        print("Example: python 1_collect_links.py https://www.geeksforgeeks.org/operating-systems/operating-systems/")
        sys.exit(1)

    index_url = sys.argv[1].strip()
    page_title, links = extract_links(index_url)

    output = {
        "source_url":  index_url,
        "title":       page_title,
        "total_links": len(links),
        "links":       links
    }

    with open("links.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Found {len(links)} links across sections:")
    # Print section summary
    from collections import Counter
    counts = Counter(l['section'] for l in links)
    for sec, count in counts.most_common():
        print(f"  {sec[:60]:<60} {count} links")

    print(f"\n✓ Saved to links.json")
    print(f"  Next step: python 2_build_pdf.py")

if __name__ == "__main__":
    main()