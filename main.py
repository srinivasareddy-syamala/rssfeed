from fastapi import FastAPI
import feedparser
import requests
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import os

app = FastAPI()

# =============================
# CONFIG
# =============================
RSS_FEEDS = [
    "https://www.moneycontrol.com/rss/business.xml",
    "https://feeds.reuters.com/reuters/businessNews"
]

NVIDIA_API_KEY = os.getenv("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")

HEADERS = {
    "Authorization": f"Bearer {NVIDIA_API_KEY}",
    "Content-Type": "application/json"
}

news_db = []

KEYWORDS = ["stock", "market", "rbi", "inflation", "crypto", "economy"]

# =============================
# FILTER
# =============================
def is_finance_news(title):
    return any(k in title.lower() for k in KEYWORDS)

# =============================
# NVIDIA SUMMARY
# =============================
def summarize_news(title, content):
    url = "https://integrate.api.nvidia.com/v1/chat/completions"

    payload = {
        "model": "meta/llama3-8b-instruct",
        "messages": [{
            "role": "user",
            "content": f"Summarize this financial news in 3 lines:\n{title}\n{content}"
        }],
        "temperature": 0.3,
        "max_tokens": 150
    }

    try:
        res = requests.post(url, headers=HEADERS, json=payload, timeout=10)
        return res.json()["choices"][0]["message"]["content"]
    except:
        return "Summary unavailable"

# =============================
# FETCH NEWS
# =============================
def fetch_news():
    global news_db

    for url in RSS_FEEDS:
        feed = feedparser.parse(url)

        for entry in feed.entries[:5]:
            title = entry.title
            link = entry.link
            content = entry.get("summary", "")

            if not is_finance_news(title):
                continue

            if any(n["title"] == title for n in news_db):
                continue

            summary = summarize_news(title, content)

            news_db.append({
                "title": title,
                "summary": summary,
                "link": link,
                "time": datetime.now().strftime("%Y-%m-%d %H:%M")
            })

    news_db = news_db[-20:]

# =============================
# SCHEDULER
# =============================
scheduler = BackgroundScheduler()
scheduler.add_job(fetch_news, "interval", minutes=10)
scheduler.start()

# =============================
# API
# =============================
@app.on_event("startup")
def startup():
    fetch_news()

@app.get("/")
def home():
    return {"status": "running"}

@app.get("/news")
def get_news():
    return news_db

@app.get("/refresh")
def refresh():
    fetch_news()
    return {"status": "updated"}
