import uuid
from fastapi import APIRouter, BackgroundTasks, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
from model import NewsItem
from database import get_db
from lib import NEWS_SOURCES
from ai_services import generate_editors_take
from utils import strip_html_tags
import os
from scraper import scrape_and_process
import logging
from datetime import datetime, timedelta

router = APIRouter()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API Endpoints
@router.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "TechPulse Scraper API",
        "status": "running",
        "version": "1.0.0",
        "ai_model": "Gemini 2.5 Flash Lite"
    }


@router.get("/health")
async def health_check():
    """Detailed health check"""
    db = next(get_db())
    try:
        total_items = db.query(NewsItem).count()
        
        telegram_ok = bool(os.getenv("TELEGRAM_CHAT_ID")and os.getenv("TELEGRAM_BOT_TOKEN"))
        
        gemini_ok = bool(os.getenv("GEMINI_API_KEY"))
        
        return {
            "status": "healthy",
            "database": {
                "connected": True,
                "total_items": total_items
            },
            "telegram": {
                "configured": telegram_ok
            },
            "gemini": {
                "configured": gemini_ok
            }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
    finally:
        db.close()


@router.post("/scrape")
async def trigger_scrape(background_tasks: BackgroundTasks, niche: Optional[str] = None):
    """
    Manually trigger scraping
    
    - **niche**: Optional. Specify 'ai' or 'devtools' to scrape only that niche
    """
    db = next(get_db())
    
    try:
        niches_to_scrape = [niche] if niche and niche in ["ai", "devtools"] else ["ai", "devtools"]
        total_new_items = 0
        
        logger.info(f"🚀 Manual scrape triggered for: {', '.join(niches_to_scrape)}")
        
        for n in niches_to_scrape:
            count = await scrape_and_process(n, db)
            total_new_items += count
        
        return {
            "status": "success",
            "message": f"Scraping completed successfully",
            "niches_scraped": niches_to_scrape,
            "new_items_found": total_new_items,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Scraping error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        db.close()


@router.get("/news")
async def get_news(
    niche: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20
):
    """
    Get news items with filters
    
    - **niche**: Filter by 'ai' or 'devtools'
    - **status**: Filter by 'pending', 'notified', 'posted', 'rejected'
    - **limit**: Number of items to return (default: 20)
    """
    db = next(get_db())
    
    try:
        query = db.query(NewsItem).order_by(NewsItem.scraped_at.desc())
        
        if niche:
            query = query.filter(NewsItem.niche == niche)
        
        if status:
            query = query.filter(NewsItem.status == status)
        
        items = query.limit(limit).all()
        
        return {
            "count": len(items),
            "filters": {
                "niche": niche,
                "status": status,
                "limit": limit
            },
            "items": [
                {
                    "id": str(item.id),
                    "title": item.title,
                    "summary": item.summary[:200] + "..." if item.summary and len(item.summary) > 200 else item.summary,
                    "niche": item.niche,
                    "company": item.company,
                    "relevance_score": item.relevance_score,
                    "impact_level": item.impact_level,
                    "generated_tweet": item.generated_tweet,
                    "url": item.url,
                    "published_at": item.published_at.isoformat() if item.published_at else None,
                    "scraped_at": item.scraped_at.isoformat(),
                    "status": item.status
                }
                for item in items
            ]
        }
    finally:
        db.close()


@router.get("/news/{item_id}")
async def get_news_item(item_id: str):
    """Get a single news item by ID"""
    db = next(get_db())
    
    try:
        item = db.query(NewsItem).filter(NewsItem.id == uuid.UUID(item_id)).first()
        
        if not item:
            raise HTTPException(status_code=404, detail="News item not found")
        
        return {
            "id": str(item.id),
            "title": item.title,
            "summary": item.summary,
            "url": item.url,
            "source": item.source,
            "company": item.company,
            "niche": item.niche,
            "relevance_score": item.relevance_score,
            "impact_level": item.impact_level,
            "generated_tweet": item.generated_tweet,
            "published_at": item.published_at.isoformat() if item.published_at else None,
            "scraped_at": item.scraped_at.isoformat(),
            "notified_at": item.notified_at.isoformat() if item.notified_at else None,
            "status": item.status
        }
    finally:
        db.close()


@router.patch("/news/{item_id}/status")
async def update_status(item_id: str, new_status: str):
    """
    Update news item status
    
    Used to mark items as 'posted', 'rejected', etc.
    """
    db = next(get_db())
    
    try:
        item = db.query(NewsItem).filter(NewsItem.id == uuid.UUID(item_id)).first()
        
        if not item:
            raise HTTPException(status_code=404, detail="News item not found")
        
        # Validate status
        valid_statuses = ["pending", "notified", "posted", "rejected"]
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        item.status = new_status
        logger.info(f"Updated item {item_id} status to: {new_status}")
        
        return {
            "status": "success",
            "item_id": item_id,
            "new_status": new_status,
            "message": f"Status updated to {new_status}"
        }
    finally:
        db.close()


@router.get("/stats")
async def get_stats():
    """Get scraping statistics"""
    db = next(get_db())
    
    try:
        total = db.query(NewsItem).count()
        
        by_niche = {
            "ai": db.query(NewsItem).filter(NewsItem.niche == "ai").count(),
            "devtools": db.query(NewsItem).filter(NewsItem.niche == "devtools").count()
        }
        
        by_status = {
            "pending": db.query(NewsItem).filter(NewsItem.status == "pending").count(),
            "notified": db.query(NewsItem).filter(NewsItem.status == "notified").count(),
            "posted": db.query(NewsItem).filter(NewsItem.status == "posted").count(),
            "rejected": db.query(NewsItem).filter(NewsItem.status == "rejected").count()
        }
        
        recent_24h = db.query(NewsItem).filter(
            NewsItem.scraped_at >= datetime.utcnow() - timedelta(hours=24)
        ).count()
        
        recent_7d = db.query(NewsItem).filter(
            NewsItem.scraped_at >= datetime.utcnow() - timedelta(days=7)
        ).count()
        
        # Average relevance score
        avg_score = db.query(NewsItem).filter(
            NewsItem.relevance_score.isnot(None)
        ).all()
        avg_relevance = sum(item.relevance_score for item in avg_score) / len(avg_score) if avg_score else 0
        
        return {
            "total_items": total,
            "by_niche": by_niche,
            "by_status": by_status,
            "recent_activity": {
                "last_24h": recent_24h,
                "last_7d": recent_7d
            },
            "metrics": {
                "average_relevance_score": round(avg_relevance, 2)
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    finally:
        db.close()


@router.get("/sources")
async def list_sources():
    """List all configured news sources"""
    all_sources = []
    
    for niche, sources in NEWS_SOURCES.items():
        for source in sources:
            all_sources.append({
                "name": source["name"],
                "company": source["company"],
                "niche": niche,
                "type": source["type"],
                "url": source["url"]
            })
    
    return {
        "total_sources": len(all_sources),
        "by_niche": {
            "ai": len(NEWS_SOURCES["ai"]),
            "devtools": len(NEWS_SOURCES["devtools"])
        },
        "sources": all_sources
    }


@router.get("/newsletter")
async def generate_newsletter(
    with_take: bool = False,
    days: int = 7,
    limit: int = 5
):
    """
    Generate a Substack-ready newsletter from recent news
    
    - **with_take**: Include AI-generated editor's take (uses ~200 tokens)
    - **days**: How many days back to look (default: 7)
    - **limit**: Number of items per niche (default: 5)
    """
    db = next(get_db())
    
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Get top AI news
        ai_news = db.query(NewsItem).filter(
            NewsItem.niche == "ai",
            NewsItem.scraped_at >= cutoff_date
        ).order_by(NewsItem.relevance_score.desc()).limit(limit).all()
        
        # Get top DevTools news
        devtools_news = db.query(NewsItem).filter(
            NewsItem.niche == "devtools",
            NewsItem.scraped_at >= cutoff_date
        ).order_by(NewsItem.relevance_score.desc()).limit(limit).all()
        
        all_news = ai_news + devtools_news
        
        if not all_news:
            return {
                "status": "empty",
                "message": "No news items found for the selected period",
                "markdown": ""
            }
        
        # Build newsletter markdown
        newsletter = f"""# TechPulse Weekly 🚀

*Your curated AI & DevTools news — {datetime.utcnow().strftime('%B %d, %Y')}*

---

## 🤖 Top AI News

"""
        
        for i, item in enumerate(ai_news, 1):
            clean_summary = strip_html_tags(item.summary)[:200] if item.summary else 'No summary available'
            newsletter += f"""**{i}. [{item.title}]({item.url})**
*{item.company or item.source} • Score: {item.relevance_score:.1f}/10*

{clean_summary}...

"""
        
        if not ai_news:
            newsletter += "*No AI news this week*\n\n"
        
        newsletter += """---

## 🛠️ Top DevTools News

"""
        
        for i, item in enumerate(devtools_news, 1):
            clean_summary = strip_html_tags(item.summary)[:200] if item.summary else 'No summary available'
            newsletter += f"""**{i}. [{item.title}]({item.url})**
*{item.company or item.source} • Score: {item.relevance_score:.1f}/10*

{clean_summary}...

"""
        
        if not devtools_news:
            newsletter += "*No DevTools news this week*\n\n"
        
        # Optional editor's take
        if with_take:
            editors_take = generate_editors_take(all_news)
            newsletter += f"""---

## 📝 Editor's Take

{editors_take}

"""
        
        newsletter += """---

*Curated by TechPulseByJosho • [Subscribe for more](your-substack-url)*
"""
        
        return {
            "status": "success",
            "stats": {
                "ai_items": len(ai_news),
                "devtools_items": len(devtools_news),
                "period_days": days,
                "includes_editors_take": with_take
            },
            "markdown": newsletter
        }
    
    finally:
        db.close()
