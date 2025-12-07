"""
Database models and enums
"""
import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, String, Float, DateTime, Text, ARRAY
from sqlalchemy.dialects.postgresql import UUID, JSONB

from database import Base


# Enums
class Niche(str, Enum):
    AI = "ai"
    DEVTOOLS = "devtools"
    BOTH = "both"


class Status(str, Enum):
    PENDING = "pending"
    NOTIFIED = "notified"
    POSTED = "posted"
    REJECTED = "rejected"


# Database Models
class NewsItem(Base):
    __tablename__ = "news_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String, nullable=False)
    summary = Column(Text)
    url = Column(String, unique=True, nullable=False)
    url_hash = Column(String, unique=True, nullable=False)
    source = Column(String, nullable=False)
    company = Column(String)
    niche = Column(String, nullable=False)
    category = Column(String)
    relevance_score = Column(Float)
    impact_level = Column(String)
    published_at = Column(DateTime)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default=Status.PENDING.value)
    generated_tweet = Column(Text)
    raw_content = Column(JSONB)
    tags = Column(ARRAY(String))
    notified_at = Column(DateTime)