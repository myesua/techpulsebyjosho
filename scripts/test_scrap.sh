# ===========================================
# scripts/test_scrape.sh
# Test scraping locally
# ===========================================
#!/bin/bash

echo "🧪 Testing scrape endpoint..."
curl -X POST http://localhost:8000/scrape

echo ""
echo "📊 Getting stats..."
curl http://localhost:8000/stats

echo ""
echo "📰 Getting latest news..."
curl http://localhost:8000/news?limit=5