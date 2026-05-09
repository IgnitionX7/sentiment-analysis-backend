import os
from atproto import Client


_client = None


def _get_client():
    global _client
    if _client is None:
        handle = os.getenv("BLUESKY_HANDLE")
        app_password = os.getenv("BLUESKY_APP_PASSWORD")
        if not handle or not app_password:
            raise RuntimeError("BLUESKY_HANDLE and BLUESKY_APP_PASSWORD must be set in environment")
        _client = Client()
        _client.login(handle, app_password)
    return _client


def _post_url(uri, handle):
    rkey = uri.split("/")[-1]
    return f"https://bsky.app/profile/{handle}/post/{rkey}"


def fetch_posts(keyword, limit=10):
    """Fetch Bluesky posts matching a keyword via the AT Protocol.

    Requires BLUESKY_HANDLE and BLUESKY_APP_PASSWORD in the environment.
    Returns the same shape as news_client.fetch_articles so the sentiment
    pipeline works without modification.
    """
    client = _get_client()
    response = client.app.bsky.feed.search_posts(
        params={
            "q": keyword,
            "limit": limit,
            "sort": "latest",
            "lang": "en",
        }
    )

    posts = []
    for post in response.posts:
        posts.append({
            "title": post.record.text,
            "description": "",
            "source": f"@{post.author.handle}",
            "url": _post_url(post.uri, post.author.handle),
            "published_at": post.record.created_at,
        })

    return posts
