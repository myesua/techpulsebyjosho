"""
Helper utility functions for news scraping
"""
import hashlib
import logging
import re
from datetime import datetime
from typing import List

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def strip_html_tags(text: str) -> str:
    """Remove HTML tags from text and clean up whitespace"""
    if not text:
        return ""
    # Remove HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    # Clean up multiple whitespace/newlines
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean


def generate_url_hash(url: str) -> str:
    """Generate hash for URL deduplication"""
    return hashlib.md5(url.encode()).hexdigest()


def extract_rss_feed(feed_url: str) -> List[dict]:
    """Extract entries from RSS feed"""
    try:
        feed = feedparser.parse(feed_url)
        entries = []
        
        for entry in feed.entries[:10]:  # Latest 10 items
            # Parse published date
            published_at = datetime.utcnow()
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    published_at = datetime(*entry.published_parsed[:6])
                except (TypeError, ValueError) as e:
                    logger.debug(f"Could not parse date for entry: {e}")
            
            entries.append({
                "title": entry.get("title", ""),
                "summary": entry.get("summary", entry.get("description", "")),
                "url": entry.get("link", ""),
                "published_at": published_at,
            })
        
        return entries
    except Exception as e:
        logger.error(f"Error parsing RSS feed {feed_url}: {e}")
        return []


def scrape_web_source(url: str) -> List[dict]:
    """Scrape news from web page (fallback for non-RSS sources like Anthropic)"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        entries = []
        
        # Generic scraping: look for article/news elements
        # This works for many news pages, customize selectors per-site if needed
        articles = soup.find_all("article") or soup.find_all("div", class_=lambda x: x and "post" in x.lower())
        
        for article in articles[:10]:
            # Try to find title
            title_elem = article.find(["h1", "h2", "h3", "a"])
            title = title_elem.get_text(strip=True) if title_elem else ""
            
            # Try to find link
            link_elem = article.find("a", href=True)
            link = link_elem["href"] if link_elem else ""
            if link and not link.startswith("http"):
                # Handle relative URLs
                from urllib.parse import urljoin
                link = urljoin(url, link)
            
            # Try to find summary/description
            summary_elem = article.find("p")
            summary = summary_elem.get_text(strip=True) if summary_elem else ""
            
            if title and link:
                entries.append({
                    "title": title,
                    "summary": summary,
                    "url": link,
                    "published_at": datetime.utcnow(),  # Web scraping rarely has reliable dates
                })
        
        logger.info(f"Scraped {len(entries)} items from {url}")
        return entries
        
    except requests.RequestException as e:
        logger.error(f"Error fetching web page {url}: {e}")
        return []
    except Exception as e:
        logger.error(f"Error scraping web source {url}: {e}")
        return []
