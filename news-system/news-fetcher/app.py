import os
import time
import threading
from typing import List, Dict, NoReturn

from fastapi import FastAPI
import feedparser
import redis

app = FastAPI()

REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
REDIS_CHANNEL: str = os.getenv("REDIS_CHANNEL", "news")
FETCH_INTERVAL_SECONDS: int = int(os.getenv("FETCH_INTERVAL_SECONDS", "180"))

RSS_FEED_URLS: List[str] = [
    url.strip()
    for url in os.getenv("NEWS_FEEDS", "").split(",")
    if url.strip()
]

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

MAX_ENTRIES_PER_FEED: int = 20
MAX_SUMMARY_CHARS: int = 500


def fetch_news_once() -> List[Dict]:
    collected_articles: List[Dict] = []
    for feed_url in RSS_FEED_URLS:
        try:
            parsed = feedparser.parse(feed_url)
            source_name = parsed.feed.get("title", feed_url)
            for entry in parsed.entries[:MAX_ENTRIES_PER_FEED]:
                article = {
                    "title": (entry.get("title") or "").strip(),
                    "link": (entry.get("link") or "").strip(),
                    "summary": (entry.get("summary") or "")[:MAX_SUMMARY_CHARS],
                    "source": source_name,
                }
                collected_articles.append(article)
        except Exception as ex:
            print(f"[fetcher] failed to parse feed {feed_url}: {ex}")
    return collected_articles


def publish_news_forever() -> NoReturn:
    while True:
        fetched_articles = fetch_news_once()
        for article in fetched_articles:
            redis_client.publish(REDIS_CHANNEL, str(article))
        time.sleep(FETCH_INTERVAL_SECONDS)


@app.get("/health")
def healthcheck():
    return {
        "status": "ok",
        "feeds_count": len(RSS_FEED_URLS),
        "fetch_interval_seconds": FETCH_INTERVAL_SECONDS,
    }


@app.on_event("startup")
def start_background_publisher():
    threading.Thread(target=publish_news_forever, daemon=True).start()
