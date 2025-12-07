"""
Telegram notification service
"""
import os
import logging

from telegram import Bot
from telegram.constants import ParseMode
from dotenv import load_dotenv

from model import NewsItem
from utils import strip_html_tags

load_dotenv()

logger = logging.getLogger(__name__)

# Configure Telegram (with graceful handling for missing credentials)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

telegram_bot = None
if TELEGRAM_BOT_TOKEN:
    telegram_bot = Bot(token=TELEGRAM_BOT_TOKEN)
else:
    logger.warning("⚠️ TELEGRAM_BOT_TOKEN not set - Telegram notifications disabled")


async def send_telegram_notification(news_item: NewsItem):
    """Send news item to Telegram"""
    if not telegram_bot or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram not configured - skipping notification")
        return
    
    try:
        # Format impact level with emoji
        impact_emoji = {
            "major": "🔥",
            "medium": "⚡",
            "minor": "📌"
        }
        emoji = impact_emoji.get(news_item.impact_level, "📌")
        
        # Clean HTML from text fields to avoid Telegram parsing errors
        clean_title = strip_html_tags(news_item.title)
        clean_summary = strip_html_tags(news_item.summary)[:300] if news_item.summary else 'No summary available'
        
        message = f"""
{emoji} <b>New {news_item.niche.upper()} News</b>

<b>{clean_title}</b>

📊 Relevance: {news_item.relevance_score:.1f}/10
🏢 Source: {news_item.company or news_item.source}
⏰ Published: {news_item.published_at.strftime('%H:%M %p') if news_item.published_at else 'Recently'}

<b>📱 Ready-to-Tweet:</b>
<code>{news_item.generated_tweet}</code>

<b>📄 Summary:</b>
{clean_summary}...

🔗 <a href="{news_item.url}">Read more</a>

<i>Copy the tweet above and post manually!</i>
"""
        
        await telegram_bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=message,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=False
        )
        
        logger.info(f"✅ Sent Telegram notification: {news_item.title[:50]}...")
    
    except Exception as e:
        logger.error(f"❌ Error sending Telegram notification: {e}")
