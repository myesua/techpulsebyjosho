"""
TechPulseByJosho - AI & DevTools News Scraper
With Telegram Notifications and Gemini AI

Author: Joshua Ogunyele
Version: 1.0
"""

import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI

from database import Base, engine
from routes import router

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="TechPulseByJosho Scraper",
    description="AI & DevTools news aggregator with Gemini AI",
    version="1.0.0"
)

# Create tables
Base.metadata.create_all(bind=engine)

app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    logger.info(f"🚀 Starting TechPulse on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)