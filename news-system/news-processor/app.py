import os, ast, threading
from typing import Dict, Set

from fastapi import FastAPI
import redis
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError

app = FastAPI()

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_CHANNEL = os.getenv("REDIS_CHANNEL", "news")

MONGO_HOST = os.getenv("MONGO_HOST", "mongo")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_DB = os.getenv("MONGO_DB", "newsdb")
MONGO_COL = os.getenv("MONGO_COL", "articles")

TECH_KEYWORDS: Set[str] = {
    "machine learning","data","cloud","docker","kubernetes","linux","lvm","database","sql","ip address",
    "android","ios","iphone","pixel","google","apple","microsoft","aws","azure","mail",
    "gpu","chip","semiconductor","tech","windows","python","ai","openshift","vscode","java","cyber","networking"
}

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
mongo = MongoClient(host=MONGO_HOST, port=MONGO_PORT)
col = mongo[MONGO_DB][MONGO_COL]
col.create_index([("link", ASCENDING)], unique=True)


def is_tech(item: Dict) -> bool:
    text = f"{item.get('title','')} {item.get('summary','')}".lower()
    return any(k in text for k in TECH_KEYWORDS)


def consume_loop():
    pubsub = r.pubsub()
    pubsub.subscribe(REDIS_CHANNEL)
    for message in pubsub.listen():
        if message.get("type") != "message":
            continue
        try:
            item = ast.literal_eval(message["data"])
            if is_tech(item):
                try:
                    col.insert_one({**item, "processed": True})
                except DuplicateKeyError:
                    pass
        except Exception as ex:
            print(f"[processor] error: {ex}")


@app.get("/health")
def health():
    return {"status": "ok", "count": col.estimated_document_count()}


@app.on_event("startup")
def on_startup():
    threading.Thread(target=consume_loop, daemon=True).start()
