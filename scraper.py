"""
Main scraping and processing logic
"""
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from lib import NEWS_SOURCES
from model import NewsItem, Status
from utils import generate_url_hash, extract_rss_feed, scrape_web_source
from ai_services import calculate_relevance_score, generate_tweet_commentary
from telegram_service import send_telegram_notification

logger = logging.getLogger(__name__)


async def scrape_and_process(niche: str, db: Session):
    """Main scraping and processing function"""
    sources = NEWS_SOURCES.get(niche, [])
    new_items_count = 0
    
    logger.info(f"🔍 Starting scrape for {niche.upper()} niche...")
    
    for source in sources:
        logger.info(f"📡 Scraping {source['name']}...")
        
        try:
            # Extract entries based on source type
            if source["type"] == "rss":
                entries = extract_rss_feed(source["url"])
            else:
                entries = scrape_web_source(source["url"])
            
            logger.info(f"   Found {len(entries)} items from {source['name']}")
            
            for entry in entries:
                if not entry["url"]:
                    continue
                
                url_hash = generate_url_hash(entry["url"])
                
                # Check if already exists
                existing = db.query(NewsItem).filter(NewsItem.url_hash == url_hash).first()
                if existing:
                    logger.debug(f"   ⏭️  Skipping duplicate: {entry['title'][:50]}")
                    continue
                
                # Only process recent news (last 48 hours)
                if entry["published_at"] < datetime.utcnow() - timedelta(hours=48):
                    logger.debug(f"   ⏭️  Skipping old item: {entry['title'][:50]}")
                    continue
                
                # Calculate relevance
                logger.info(f"   🤖 Analyzing: {entry['title'][:50]}...")
                relevance_score = calculate_relevance_score(
                    entry["title"],
                    entry["summary"],
                    niche
                )
                
                # Skip low relevance items
                if relevance_score < 6.0:
                    logger.info(f"   ⏭️  Low relevance ({relevance_score:.1f}): {entry['title'][:50]}")
                    continue
                
                # Generate tweet
                logger.info(f"   ✍️  Generating tweet...")
                generated_tweet = generate_tweet_commentary(
                    entry["title"],
                    entry["summary"],
                    entry["url"],
                    niche
                )
                
                # Determine impact level
                impact_level = "major" if relevance_score >= 8.5 else "medium" if relevance_score >= 7.0 else "minor"
                
                # Create news item
                news_item = NewsItem(
                    title=entry["title"],
                    summary=entry["summary"],
                    url=entry["url"],
                    url_hash=url_hash,
                    source=source["name"],
                    company=source["company"],
                    niche=niche,
                    relevance_score=relevance_score,
                    impact_level=impact_level,
                    published_at=entry["published_at"],
                    generated_tweet=generated_tweet,
                    status=Status.PENDING.value
                )
                
                db.add(news_item)
                db.commit()
                db.refresh(news_item)
                
                # Send Telegram notification
                await send_telegram_notification(news_item)
                
                # Update status
                news_item.status = Status.NOTIFIED.value
                news_item.notified_at = datetime.utcnow()
                db.commit()
                
                new_items_count += 1
                logger.info(f"   ✅ Added: {entry['title'][:50]} (score: {relevance_score:.1f})")
        
        except Exception as e:
            logger.error(f"   ❌ Error scraping {source['name']}: {e}")
            continue
    
    logger.info(f"✨ Completed {niche.upper()} scrape: {new_items_count} new items")
    return new_items_count
