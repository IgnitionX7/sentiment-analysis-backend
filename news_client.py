import os
import requests


NEWS_API_BASE_URL = "https://newsapi.org/v2/everything"


def fetch_articles(keyword, page_size=10):
    """Fetch news articles matching a keyword from NewsAPI."""
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        raise RuntimeError("NEWS_API_KEY not set in environment")

    response = requests.get(
        NEWS_API_BASE_URL,
        params={
            "q": keyword,
            "pageSize": page_size,
            "sortBy": "relevancy",
            "searchIn": "title,description",
            "language": "en",
            "apiKey": api_key,
        },
        timeout=10,
    )

    data = response.json()

    if response.status_code != 200:
        msg = data.get("message", "Unknown error from NewsAPI")
        raise RuntimeError(f"NewsAPI error: {msg}")

    articles = []
    for article in data.get("articles", []):
        articles.append({
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "source": article.get("source", {}).get("name", ""),
            "url": article.get("url", ""),
            "published_at": article.get("publishedAt", ""),
        })

    return articles
