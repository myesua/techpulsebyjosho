AI & DevTools news aggregator with Gemini AI and Telegram notifications.

## Features

- 🤖 Scrapes AI and DevTools news from 10+ sources
- 🎯 AI-powered relevance filtering (Gemini 2.5 Flash Lite)
- ✍️ Auto-generates tweet-ready commentary
- 📱 Telegram notifications for new items
- 📊 RESTful API for management
- 🆓 100% free to run (Fly.io + Gemini free tiers)

## Quick Start

### 1. Clone & Install

```bash
git clone <your-repo>
cd techpulsebyjosho
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set Up Environment

```bash
cp .env.example .env
# Edit .env with your credentials
```

Get your credentials:
- **Gemini API**: https://makersuite.google.com/app/apikey
- **Telegram Bot**: Chat with @BotFather on Telegram
- **Telegram Chat ID**: Chat with @userinfobot on Telegram

### 3. Start Database

```bash
docker-compose up -d
```

### 4. Run Locally

```bash
python main.py
```

Visit: http://localhost:8000

### 5. Test Scraping

```bash
curl -X POST http://localhost:8000/scrape
```

Check your Telegram for notifications! 🎉

## API Endpoints

- `GET /` - Health check
- `GET /health` - Detailed health status
- `POST /scrape` - Trigger manual scrape
- `GET /news` - List news items (with filters)
- `GET /news/{id}` - Get single item
- `PATCH /news/{id}/status` - Update item status
- `GET /stats` - Get statistics
- `GET /sources` - List all sources

## Deploy to Fly.io (Free)

```bash
# Install Fly CLI
curl -L https://fly.io/install.sh | sh

# Login
flyctl auth login

# Create app with PostgreSQL
flyctl launch

# Set secrets
flyctl secrets set \
  GEMINI_API_KEY="your-key" \
  TELEGRAM_BOT_TOKEN="your-token" \
  TELEGRAM_CHAT_ID="your-id"

# Deploy
flyctl deploy
```

## Set Up Cron (Free Options)

### Option 1: Cron-job.org
1. Sign up at https://cron-job.org
2. Create cron job pointing to your `/scrape` endpoint
3. Set schedule: Every 30 minutes

### Option 2: GitHub Actions
Add `.github/workflows/scrape.yml`:

```yaml
name: Scrape News
on:
  schedule:
    - cron: '*/30 * * * *'
jobs:
  scrape:
    runs-on: ubuntu-latest
    steps:
      - run: curl -X POST https://your-app.fly.dev/scrape
```

## Customization

### Add More Sources

Edit `main.py` and add to `NEWS_SOURCES`:

```python
NEWS_SOURCES = {
    "ai": [
        # Add new source here
        {
            "name": "New AI Blog",
            "url": "https://example.com/rss",
            "type": "rss",
            "company": "Company Name",
        },
    ]
}
```

### Adjust Relevance Threshold

In `main.py`, line ~350:

```python
if relevance_score < 6.0:  # Change this number
```

Lower = more items, Higher = fewer items

### Customize Tweet Style

Edit the Gemini prompt in `generate_tweet_commentary()` function.

## Costs

- **Gemini API**: FREE (15 requests/min)
- **Telegram**: FREE
- **Fly.io**: FREE (3 VMs, 3GB storage)
- **Cron**: FREE (cron-job.org or GitHub Actions)

**Total: $0/month** 🎉

## License

MIT