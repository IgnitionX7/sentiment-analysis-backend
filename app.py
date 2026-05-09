from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from news_client import fetch_articles
from bluesky_client import fetch_posts
from sentiment import analyze_sentiment

load_dotenv()

app = Flask(__name__)
CORS(app)

VALID_SOURCES = {"bluesky", "newsapi"}


def _fetch_by_source(keyword, page_size, source):
    if source == "newsapi":
        return fetch_articles(keyword, page_size=page_size)
    return fetch_posts(keyword, limit=page_size)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/fetch", methods=["POST"])
def fetch():
    body = request.get_json(silent=True)
    if not body or "query" not in body:
        return jsonify({"error": "Missing 'query' in request body"}), 400

    keyword = body["query"].strip()
    if not keyword:
        return jsonify({"error": "'query' must not be empty"}), 400

    page_size = body.get("page_size", 10)
    source = body.get("source", "bluesky")
    if source not in VALID_SOURCES:
        return jsonify({"error": f"Invalid source. Choose from: {', '.join(VALID_SOURCES)}"}), 400

    try:
        articles = _fetch_by_source(keyword, page_size, source)
    except RuntimeError as e:
        return jsonify({"error": f"Failed to fetch posts: {e}"}), 502

    return jsonify({"articles": articles})


@app.route("/analyze", methods=["POST"])
def analyze():
    body = request.get_json(silent=True)
    if not body:
        return jsonify({"error": "Missing request body"}), 400

    # Accept pre-fetched articles list OR fall back to fetching by query
    articles = body.get("articles")

    if articles is None:
        if "query" not in body:
            return jsonify({"error": "Missing 'articles' or 'query' in request body"}), 400

        keyword = body["query"].strip()
        if not keyword:
            return jsonify({"error": "'query' must not be empty"}), 400

        page_size = body.get("page_size", 10)
        source = body.get("source", "bluesky")
        if source not in VALID_SOURCES:
            return jsonify({"error": f"Invalid source. Choose from: {', '.join(VALID_SOURCES)}"}), 400

        try:
            articles = _fetch_by_source(keyword, page_size, source)
        except RuntimeError as e:
            return jsonify({"error": f"Failed to fetch posts: {e}"}), 502

    if not articles:
        return jsonify({"results": []})

    # Build list of texts to analyze (title + description combined)
    texts = []
    for article in articles:
        text = article.get("title") or ""
        if article.get("description"):
            text += ". " + article["description"]
        texts.append(text)

    try:
        sentiments = analyze_sentiment(texts)
    except RuntimeError as e:
        return jsonify({"error": f"Sentiment analysis failed: {e}"}), 502

    # Combine articles with their sentiment scores
    results = []
    for article, sentiment in zip(articles, sentiments):
        results.append({
            **article,
            "sentiment": sentiment,
        })

    return jsonify({"results": results})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
