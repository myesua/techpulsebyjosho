"""
AI services using Gemini for relevance scoring and tweet generation
"""
import os
import re
import time
import logging

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
gemini_model = genai.GenerativeModel('gemini-2.5-flash-lite')

API_CALL_DELAY = 2

logger = logging.getLogger(__name__)


def calculate_relevance_score(title: str, summary: str, niche: str) -> float:
    """Calculate relevance score using Gemini"""
    try:
        prompt = f"""Analyze this tech news item and rate its relevance for a {niche} audience on a scale of 0-10.

Title: {title}
Summary: {summary[:500]}

Consider:
- Is this a major product launch or significant update? (high score)
- Is this just corporate news or minor update? (low score)
- Would developers/tech enthusiasts care? (high score)
- Is it too niche or too broad? (medium score)

Respond with ONLY a number from 0-10, nothing else."""

        response = gemini_model.generate_content(prompt)
        time.sleep(API_CALL_DELAY) 
        score_text = response.text.strip()
        
        numbers = re.findall(r'\d+\.?\d*', score_text)
        if numbers:
            score = float(numbers[0])
            return min(max(score, 0), 10)
        
        return 5.0 
    
    except Exception as e:
        logger.error(f"Error calculating relevance: {e}")
        return 5.0


def generate_tweet_commentary(title: str, summary: str, url: str, niche: str) -> str:
    """Generate tweet with commentary using Gemini"""
    try:
        prompt = f"""You're a developer and tech enthusiast sharing news on X (Twitter).

Create a tweet about this {niche} news:

Title: {title}
Summary: {summary[:500]}
URL: {url}

Write a tweet that:
- Starts with what this actually does (no hype words like "game-changing" or "revolutionary")
- Explains why devs would care in 1-2 sentences
- Uses plain language, not marketing speak
- Ends with the URL
- NO hashtags (they don't help with reach anymore)

Avoid: emojis, bullet points, exclamation marks, hashtags, "just dropped", "huge step"
Be: Conversational, slightly skeptical, informative

Max 250 characters (leave room for the URL).

Generate ONLY the tweet text, nothing else:"""

        response = gemini_model.generate_content(prompt)
        time.sleep(API_CALL_DELAY)  
        tweet = response.text.strip()
        
        if url not in tweet:
            tweet = f"{tweet}\n\n{url}"
        
        if len(tweet) > 280:
            tweet = tweet[:277] + "..."
        
        return tweet
    
    except Exception as e:
        logger.error(f"Error generating tweet: {e}")
        return f"🚀 {title}\n\n{url}\n\n#{niche.upper()}"


def generate_editors_take(news_items: list) -> str:
    """Generate a short editor's take for the newsletter"""
    try:
        # Build a summary of news items for context
        news_summary = "\n".join([
            f"- {item.title} ({item.niche}, score: {item.relevance_score})"
            for item in news_items[:10]
        ])
        
        prompt = f"""You're writing the "Editor's Take" section for a weekly tech newsletter.

This week's top news:
{news_summary}

Write 2-3 sentences summarizing the key themes or trends from this week's news.
Be insightful but casual. Sound like a smart friend, not a news anchor.
Keep it under 100 words.

Write ONLY the editor's take, nothing else:"""

        response = gemini_model.generate_content(prompt)
        time.sleep(API_CALL_DELAY)  # Rate limiting
        return response.text.strip()
    
    except Exception as e:
        logger.error(f"Error generating editor's take: {e}")
        return "Busy week in tech! Check out the highlights above."
