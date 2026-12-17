import csv
import os
import re
import json
import html
import random
import hashlib
import urllib.parse
import requests
import feedparser
from requests_oauthlib import OAuth1
from datetime import datetime, timezone, timedelta
RSS_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

def fetch_rss_entries(url: str, timeout: int = 10):
    try:
        resp = requests.get(url, headers=RSS_HEADERS, timeout=timeout)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        return getattr(parsed, "entries", [])
    except Exception as exc:
        print(f"[WARN] Skipped RSS feed {url}: {exc}", flush=True)
        return []

# 1. Environment Secrets & Inputs (from GitHub Actions)
RAW_SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()
FB_PAGE_ACCESS_TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
LINKEDIN_ACCESS_TOKEN = os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip()
LINKEDIN_AUTHOR_URN = os.environ.get("LINKEDIN_AUTHOR_URN", "").strip()
X_API_KEY = os.environ.get("X_API_KEY", "").strip()
X_API_SECRET = os.environ.get("X_API_SECRET", "").strip()
X_ACCESS_TOKEN = os.environ.get("X_ACCESS_TOKEN", "").strip()
X_ACCESS_SECRET = os.environ.get("X_ACCESS_SECRET", "").strip()
SOCIAL_WEBHOOK_URL = os.environ.get("SOCIAL_WEBHOOK_URL", "").strip()
BOOKMAKER_NAME = os.environ.get("BOOKMAKER_NAME", "DTP Global").strip() or "DTP Global"
SMART_SLIP_JSON_PATH = os.environ.get("SMART_SLIP_JSON_PATH", "data/smart_combo_slip.json").strip() or "data/smart_combo_slip.json"

# Optional VAPID keys for Web Push alerts (e.g. pywebpush if installed)
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
VAPID_CLAIMS_EMAIL = os.environ.get("VAPID_CLAIMS_EMAIL", "mailto:admin@dtp-global.github.io").strip()

# Temu Marketplace Automation Config (supports either TEMU_CATALOG_CSV_URL or TEMU_SHEET_CSV_URL)
TEMU_SHEET_CSV_URL = (
    os.environ.get("TEMU_CATALOG_CSV_URL", "").strip()
    or os.environ.get("TEMU_SHEET_CSV_URL", "").strip()
)
TEMU_MASTER_JSON_PATH = os.environ.get("TEMU_MASTER_JSON_PATH", "data/temu_master_catalog.json").strip() or "data/temu_master_catalog.json"
TEMU_PRODUCTS_JSON_PATH = os.environ.get("TEMU_PRODUCTS_JSON_PATH", "data/temu_products.json").strip() or "data/temu_products.json"
TEMU_PROMO_CODE = os.environ.get("TEMU_PROMO_CODE", "alf241562").strip() or "alf241562"
TEMU_DEFAULT_LINK = os.environ.get("TEMU_DEFAULT_LINK", "https://temu.to/k/earc11ebo1j").strip() or "https://temu.to/k/earc11ebo1j"
TEMU_TG_STATE_PATH = os.environ.get("TEMU_TG_STATE_PATH", "data/.last_temu_tg_post.txt").strip() or "data/.last_temu_tg_post.txt"
try:
    TEMU_ROTATE_LIMIT = max(1, int(os.environ.get("TEMU_ROTATE_LIMIT", "8").strip()))
except Exception:
    TEMU_ROTATE_LIMIT = 8
try:
    TEMU_TG_DEAL_INTERVAL_HOURS = max(0, int(os.environ.get("TEMU_TG_DEAL_INTERVAL_HOURS", "24").strip()))
except Exception:
    TEMU_TG_DEAL_INTERVAL_HOURS = 24


def normalize_supabase_url(raw_url: str) -> str:
    u = (raw_url or "").strip().strip('"').strip("'").rstrip("/")
    if not u:
        return ""
    if not u.startswith(("https://", "http://")):
        u = "https://" + u
    parsed = urllib.parse.urlparse(u)
    clean_path = re.sub(r"/rest/v1.*$", "", parsed.path or "").rstrip("/")
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, clean_path, "", "", "")).rstrip("/")


SUPABASE_URL = normalize_supabase_url(RAW_SUPABASE_URL)

WAT_TZ = timezone(timedelta(hours=1))

SITE_BASE_URL = os.environ.get("SITE_BASE_URL", "https://dtp-global.github.io").strip().rstrip("/")
SITE_URL = f"{SITE_BASE_URL}/"
JOBS_URL = f"{SITE_BASE_URL}/jobs.html"

# 2. Direct Publisher RSS Feeds (every feed carries real per-article photos)
FEEDS = [
    # Nigeria (NG)
    {"url": "https://rss.punchng.com/v1/category/latest_news", "source": "Punch NG", "lane": "trending", "region": "NG"},
    {"url": "https://pmnewsnigeria.com/feed/", "source": "P.M. News", "lane": "breaking", "region": "NG"},

    # United States (US)
    {"url": "https://feeds.npr.org/1001/rss.xml", "source": "NPR News", "lane": "trending", "region": "US"},
    {"url": "https://www.cbsnews.com/latest/rss/main", "source": "CBS News", "lane": "breaking", "region": "US"},

    # United Kingdom (UK)
    {"url": "https://feeds.bbci.co.uk/news/uk/rss.xml", "source": "BBC News UK", "lane": "trending", "region": "UK"},
    {"url": "https://www.theguardian.com/uk/rss", "source": "The Guardian UK", "lane": "breaking", "region": "UK"},

    # Europe (EU)
    {"url": "https://www.politico.eu/feed/", "source": "Politico Europe", "lane": "trending", "region": "EU"},
    {"url": "https://www.euronews.com/rss", "source": "Euronews", "lane": "breaking", "region": "EU"},

    # Russia (RU)
    {"url": "https://www.themoscowtimes.com/rss/news", "source": "The Moscow Times", "lane": "breaking", "region": "RU"},
    {"url": "https://tass.com/rss/v2.xml", "source": "TASS", "lane": "breaking", "region": "RU"},

    # Iran (IR)
    {"url": "https://www.tehrantimes.com/rss", "source": "Tehran Times", "lane": "breaking", "region": "IR"},
    {"url": "https://en.mehrnews.com/rss", "source": "Mehr News", "lane": "breaking", "region": "IR"},

    # Israel (IL)
    {"url": "https://www.timesofisrael.com/feed/", "source": "The Times of Israel", "lane": "breaking", "region": "IL"},
    {"url": "https://www.jpost.com/rss/rssfeedsisraelnews.aspx", "source": "The Jerusalem Post", "lane": "breaking", "region": "IL"},

    # Australia (AU)
    {"url": "https://www.abc.net.au/news/feed/45910/rss.xml", "source": "ABC News Australia", "lane": "trending", "region": "AU"},

    # Football Breaking & Transfer News (feeds with native per-story photos)
    {"url": "https://feeds.bbci.co.uk/sport/football/rss.xml", "source": "BBC Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://www.theguardian.com/football/rss", "source": "The Guardian Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://www.skysports.com/rss/0,20514,11095,00.xml", "source": "Sky Sports Football", "lane": "football", "region": "GLOBAL"},

    # High-Intent Tech, AI & Business (GLOBAL)
    {"url": "https://techcrunch.com/feed/", "source": "TechCrunch", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://www.theverge.com/rss/index.xml", "source": "The Verge", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://feeds.businessinsider.com/custom/all", "source": "Business Insider", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://feeds.bbci.co.uk/news/world/rss.xml", "source": "BBC World", "lane": "trending", "region": "GLOBAL"},
]

SOCCER_LEAGUES = [
    ("eng.1", "Premier League"),
    ("esp.1", "La Liga"),
    ("ita.1", "Serie A"),
    ("ger.1", "Bundesliga"),
    ("fra.1", "Ligue 1"),
    ("uefa.champions", "Champions League"),
    ("uefa.europa", "Europa League"),
    ("eng.2", "Championship"),
    ("ned.1", "Eredivisie"),
    ("por.1", "Primeira Liga"),
]

def get_all_rss_articles():
    all_articles = []
    for f in FEEDS:
        entries = fetch_rss_entries(f["url"], timeout=10)
        for e in entries:
            e["_source"] = f["source"]
            e["_lane"] = f["lane"]
            e["_region"] = f["region"]
            all_articles.append(e)
    return all_articles

def main():
    print(f"[{datetime.now(WAT_TZ)}] Starting DTP Global Worker execution (Bookmaker: {BOOKMAKER_NAME})...", flush=True)
    articles = get_all_rss_articles()
    print(f"[{datetime.now(WAT_TZ)}] Successfully fetched {len(articles)} total articles across {len(FEEDS)} feeds using fetch_rss_entries.", flush=True)
    
    os.makedirs("data", exist_ok=True)
    summary_path = "data/worker_summary.json"
    summary_data = {
        "timestamp": datetime.now(WAT_TZ).isoformat(),
        "bookmaker": BOOKMAKER_NAME,
        "articles_fetched": len(articles),
        "feeds_processed": len(FEEDS)
    }
    with open(summary_path, "w", encoding="utf-8") as sf:
        json.dump(summary_data, sf, indent=2)
    print(f"[{datetime.now(WAT_TZ)}] Worker run completed successfully. Summary saved to {summary_path}.", flush=True)

if __name__ == "__main__":
    main()
