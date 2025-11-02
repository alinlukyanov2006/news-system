import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pymongo import MongoClient

app = FastAPI()

MONGO_HOST = os.getenv("MONGO_HOST", "mongo")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_DB = os.getenv("MONGO_DB", "newsdb")
MONGO_COL = os.getenv("MONGO_COL", "articles")

mongo = MongoClient(host=MONGO_HOST, port=MONGO_PORT)
col = mongo[MONGO_DB][MONGO_COL]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/articles")
def api_articles(limit: int = 50):
    docs = list(col.find({}, {"_id": 0}).sort([("_id", -1)]).limit(limit))
    return {"count": len(docs), "items": docs}


@app.get("/", response_class=HTMLResponse)
def index():
    docs = list(col.find({}, {"_id": 0}).sort([("_id", -1)]).limit(50))
    rows = "".join(
        f'<li><a href="{d.get("link","#")}" target="_blank">{d.get("title","(no title)")}</a> '
        f'<small>({d.get("source","")})</small></li>'
        for d in docs
    )
    html = f"""
    <html>
      <head>
        <meta charset="utf-8"/>
        <title>Tech News</title>
        <style>
          body{{font-family:system-ui,Arial;margin:2rem;}}
          h1{{margin-bottom:0.5rem}}
          ul{{line-height:1.6}}
        </style>
      </head>
      <body>
        <h1>Tech News</h1>
        <p><a href="/api/articles" target="_blank">JSON API</a></p>
        <ul>{rows or "<li>אין כתבות עדיין</li>"}</ul>
      </body>
    </html>
    """
    return HTMLResponse(html)
