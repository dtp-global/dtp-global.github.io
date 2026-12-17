import csv
import os
import re
import json
import html
import random
import hashlib
import urllib.parse
from datetime import datetime, timezone, timedelta

import requests
import feedparser
from requests_oauthlib import OAuth1

RSS_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "application/rss+xml;q=0.8,*/*;q=0.7"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

SOCCER_KEYWORDS = (
    "football",
    "soccer",
    "premier league",
    "champions league",
    "europa league",
    "la liga",
    "serie a",
    "bundesliga",
    "ligue 1",
    "mls",
    "world cup",
    "transfer",
    "goal",
    "striker",
    "midfielder",
    "goalkeeper",
    "manager",
    "fc ",
    " arsenal",
    "chelsea",
    "liverpool",
    "manchester",
    "real madrid",
    "barcelona",
    "juventus",
    "bayern",
    "psg",
    "super eagles",
)

NON_SOCCER_SPORTS_KEYWORDS = (
    "darts",
    "snooker",
    "golf",
    "tennis",
    "cricket",
    "rugby",
    "boxing",
    "ufc",
    "formula 1",
    "f1",
    "nba",
    "nfl",
    "mlb",
    "nhl",
)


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
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    or os.environ.get("SUPABASE_KEY", "").strip()
    or os.environ.get("SUPABASE_ANON_KEY", "").strip()
)
SUPABASE_TABLE = os.environ.get("SUPABASE_NEWS_TABLE", "").strip()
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
SMART_SLIP_JSON_PATH = (
    os.environ.get("SMART_SLIP_JSON_PATH", "data/smart_combo_slip.json").strip()
    or "data/smart_combo_slip.json"
)

# Optional VAPID keys for Web Push alerts (e.g. pywebpush if installed)
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
VAPID_CLAIMS_EMAIL = (
    os.environ.get("VAPID_CLAIMS_EMAIL", "mailto:admin@dtp-global.github.io").strip()
)

# Temu Marketplace Automation Config (supports either TEMU_CATALOG_CSV_URL or TEMU_SHEET_CSV_URL)
TEMU_SHEET_CSV_URL = (
    os.environ.get("TEMU_CATALOG_CSV_URL", "").strip()
    or os.environ.get("TEMU_SHEET_CSV_URL", "").strip()
)
TEMU_MASTER_JSON_PATH = (
    os.environ.get("TEMU_MASTER_JSON_PATH", "data/temu_master_catalog.json").strip()
    or "data/temu_master_catalog.json"
)
TEMU_PRODUCTS_JSON_PATH = (
    os.environ.get("TEMU_PRODUCTS_JSON_PATH", "data/temu_products.json").strip()
    or "data/temu_products.json"
)
TEMU_PROMO_CODE = os.environ.get("TEMU_PROMO_CODE", "alf241562").strip() or "alf241562"
TEMU_DEFAULT_LINK = (
    os.environ.get("TEMU_DEFAULT_LINK", "https://temu.to/k/earc11ebo1j").strip()
    or "https://temu.to/k/earc11ebo1j"
)
TEMU_TG_STATE_PATH = (
    os.environ.get("TEMU_TG_STATE_PATH", "data/.last_temu_tg_post.txt").strip()
    or "data/.last_temu_tg_post.txt"
)
try:
    TEMU_ROTATE_LIMIT = max(1, int(os.environ.get("TEMU_ROTATE_LIMIT", "8").strip()))
except Exception:
    TEMU_ROTATE_LIMIT = 8
try:
    TEMU_TG_DEAL_INTERVAL_HOURS = max(
        0, int(os.environ.get("TEMU_TG_DEAL_INTERVAL_HOURS", "24").strip())
    )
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

SITE_BASE_URL = (
    os.environ.get("SITE_BASE_URL", "https://dtp-global.github.io").strip().rstrip("/")
)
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
    {"url": "https://www.cnbc.com/id/100003114/device/rss/rss.html", "source": "CNBC US", "lane": "trending", "region": "US"},
    {"url": "https://www.pbs.org/newshour/feeds/rss/headlines", "source": "PBS NewsHour", "lane": "breaking", "region": "US"},
    {"url": "https://abcnews.go.com/abcnews/topstories", "source": "ABC News US", "lane": "breaking", "region": "US"},

    # United Kingdom (UK)
    {"url": "https://feeds.bbci.co.uk/news/uk/rss.xml", "source": "BBC News UK", "lane": "trending", "region": "UK"},
    {"url": "https://feeds.skynews.com/feeds/rss/uk.xml", "source": "Sky News UK", "lane": "breaking", "region": "UK"},

    # Europe (EU)
    {"url": "https://www.politico.eu/feed/", "source": "Politico Europe", "lane": "trending", "region": "EU"},
    {"url": "https://feeds.bbci.co.uk/news/world/europe/rss.xml", "source": "BBC Europe", "lane": "breaking", "region": "EU"},

    # Russia (RU)
    {"url": "https://www.themoscowtimes.com/rss/news", "source": "The Moscow Times", "lane": "breaking", "region": "RU"},
    {"url": "https://tass.com/rss/v2.xml", "source": "TASS", "lane": "breaking", "region": "RU"},

    # Iran (IR)
    {"url": "https://www.tehrantimes.com/rss", "source": "Tehran Times", "lane": "breaking", "region": "IR"},
    {"url": "https://en.mehrnews.com/rss", "source": "Mehr News", "lane": "breaking", "region": "IR"},

    # Israel (IL)
    {"url": "https://www.jpost.com/rss/rssfeedsisraelnews.aspx", "source": "The Jerusalem Post", "lane": "breaking", "region": "IL"},
    {"url": "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", "source": "BBC Middle East", "lane": "breaking", "region": "IL"},

    # Australia (AU)
    {"url": "https://www.abc.net.au/news/feed/45910/rss.xml", "source": "ABC News Australia", "lane": "trending", "region": "AU"},

    # Football Breaking & Transfer News (feeds with native per-story photos)
    {"url": "https://feeds.bbci.co.uk/sport/football/rss.xml", "source": "BBC Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://www.skysports.com/rss/0,20514,11095,00.xml", "source": "Sky Sports Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://feeds.bbci.co.uk/sport/rss.xml", "source": "BBC Sport", "lane": "football", "region": "GLOBAL"},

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


def clean_text(raw: str, max_len: int = 320) -> str:
    if not raw:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", str(raw))
    unescaped = html.unescape(no_tags)
    collapsed = re.sub(r"\s+", " ", unescaped).strip()
    if len(collapsed) > max_len:
        return collapsed[: max_len - 3].rstrip() + "..."
    return collapsed


def resolve_lane(default_lane: str, title: str, summary: str, link: str) -> str:
    if default_lane != "football":
        return default_lane
    haystack = f" {title} {summary} {link} ".lower()
    if any(kw in haystack for kw in NON_SOCCER_SPORTS_KEYWORDS) and not any(
        kw in haystack for kw in ("soccer", "premier league", "champions league", "la liga", "serie a", "bundesliga", "ligue 1", "mls")
    ):
        return "trending"
    if "/sport/football/" in haystack or "/football/" in haystack or any(kw in haystack for kw in SOCCER_KEYWORDS):
        return "football"
    return "trending"


def extract_image_url(entry) -> str:
    for attr in ("media_content", "media_thumbnail"):
        items = getattr(entry, attr, None) or []
        if isinstance(items, list) and items:
            url = items[0].get("url") if isinstance(items[0], dict) else getattr(items[0], "url", "")
            if url and str(url).startswith(("http://", "https://")):
                return str(url).strip()
    links = getattr(entry, "links", None) or []
    for lnk in links:
        href = lnk.get("href", "") if isinstance(lnk, dict) else getattr(lnk, "href", "")
        rel = lnk.get("rel", "") if isinstance(lnk, dict) else getattr(lnk, "rel", "")
        mime = (lnk.get("type", "") if isinstance(lnk, dict) else getattr(lnk, "type", "")).lower()
        if href and ("image" in mime or rel == "enclosure") and str(href).startswith(("http://", "https://")):
            return str(href).strip()
    blob = f"{getattr(entry, 'summary', '')} {getattr(entry, 'description', '')}"
    match = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', blob, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return ""


def parse_published_iso(entry) -> str:
    for key in ("published_parsed", "updated_parsed"):
        parsed_dt = getattr(entry, key, None)
        if parsed_dt:
            try:
                dt = datetime(*parsed_dt[:6], tzinfo=timezone.utc).astimezone(WAT_TZ)
                return dt.isoformat()
            except Exception:
                pass
    return datetime.now(WAT_TZ).isoformat()


def normalize_entry(entry) -> dict:
    title = clean_text(getattr(entry, "title", ""), max_len=200)
    link = (getattr(entry, "link", "") or "").strip()
    raw_summary = (
        getattr(entry, "summary", "")
        or getattr(entry, "description", "")
        or title
    )
    summary = clean_text(raw_summary, max_len=240) or title
    source = entry.get("_source", "DTP Global")
    lane = resolve_lane(entry.get("_lane", "trending"), title, summary, link)
    region = entry.get("_region", "GLOBAL")
    image_url = extract_image_url(entry)
    published_at = parse_published_iso(entry)

    digest_basis = f"{link or title}|{source}|{region}"
    digest_hex = hashlib.sha256(digest_basis.encode("utf-8")).hexdigest()
    article_id = (
        f"{digest_hex[0:8]}-{digest_hex[8:12]}-{digest_hex[12:16]}-"
        f"{digest_hex[16:20]}-{digest_hex[20:32]}"
    )

    return {
        "id": article_id,
        "status": "published",
        "title": title,
        "summary": summary,
        "source_name": source,
        "source_url": link,
        "media_url": image_url,
        "media_type": "image" if image_url else "none",
        "feed_lane": lane,
        "region": region,
        "is_pinned": False,
        "likes_count": 0,
        "created_at": published_at,
        "url": link,
        "image_url": image_url,
        "source": source,
        "lane": lane,
        "published_at": published_at,
    }


def get_all_rss_articles():
    all_articles = []
    seen_ids = set()
    for f in FEEDS:
        entries = fetch_rss_entries(f["url"], timeout=10)
        for e in entries:
            e["_source"] = f["source"]
            e["_lane"] = f["lane"]
            e["_region"] = f["region"]
            item = normalize_entry(e)
            if not item["title"] or item["id"] in seen_ids:
                continue
            seen_ids.add(item["id"])
            all_articles.append(item)
    all_articles.sort(key=lambda x: x["published_at"], reverse=True)
    return all_articles


def save_static_feeds(articles: list):
    os.makedirs("data", exist_ok=True)
    payload = {
        "updated_at": datetime.now(WAT_TZ).isoformat(),
        "bookmaker": BOOKMAKER_NAME,
        "count": len(articles),
        "articles": articles[:250],
    }
    for filename in ("data/articles.json", "data/news.json", "data/feed.json"):
        with open(filename, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[INFO] Wrote {len(payload['articles'])} articles to data/articles.json, news.json, and feed.json.", flush=True)


def push_to_supabase(articles: list) -> int:
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("[WARN] SUPABASE_URL or SUPABASE_KEY missing; skipping Supabase upsert.", flush=True)
        return 0

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }

    target_table = SUPABASE_TABLE or "feed_posts"
    feed_posts_columns = {
        "id",
        "status",
        "title",
        "summary",
        "source_name",
        "source_url",
        "media_url",
        "media_type",
        "feed_lane",
        "region",
        "is_pinned",
        "likes_count",
        "created_at",
    }

    seen_urls = set()
    rows = []
    for item in articles:
        src_url = (item.get("source_url") or "").strip()
        if not item.get("media_url") or not src_url or src_url in seen_urls:
            continue
        seen_urls.add(src_url)
        row = {k: v for k, v in item.items() if k in feed_posts_columns}
        row["media_type"] = "image"
        rows.append(row)
        if len(rows) >= 120:
            break

    if not rows:
        print(f"[WARN] No unique articles with media_url and source_url to upsert into '{target_table}'.", flush=True)
        return 0

    for conflict_col in ("source_url", "id"):
        endpoint = f"{SUPABASE_URL}/rest/v1/{target_table}?on_conflict={conflict_col}"
        try:
            resp = requests.post(endpoint, headers=headers, json=rows, timeout=15)
            if resp.status_code in (200, 201, 204):
                print(
                    f"[INFO] Upserted {len(rows)} articles into Supabase table '{target_table}' (on_conflict={conflict_col}).",
                    flush=True,
                )
                return len(rows)
            if "42P10" in resp.text and conflict_col == "source_url":
                continue
            print(
                f"[WARN] Supabase upsert to '{target_table}' returned HTTP {resp.status_code}: {resp.text[:300]}",
                flush=True,
            )
            break
        except Exception as exc:
            print(f"[WARN] Supabase request error for '{target_table}': {exc}", flush=True)
            break

    return 0


def post_telegram_top_headline(articles: list):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID or not articles:
        return
    top = articles[0]
    msg = (
        f"*{html.escape(top['title'])}*\n"
        f"_{html.escape(top['source_name'])} • {html.escape(top['region'])}_\n"
        f"{html.escape(top['source_url'])}"
    )
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={
                "chat_id": TELEGRAM_CHANNEL_ID,
                "text": msg,
                "parse_mode": "Markdown",
                "disable_web_page_preview": False,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            print("[INFO] Sent latest top headline to Telegram.", flush=True)
    except Exception as exc:
        print(f"[WARN] Telegram send skipped: {exc}", flush=True)


def main():
    print(f"[{datetime.now(WAT_TZ)}] Starting DTP Global Worker execution (Bookmaker: {BOOKMAKER_NAME})...", flush=True)
    articles = get_all_rss_articles()
    print(
        f"[{datetime.now(WAT_TZ)}] Fetched {len(articles)} unique articles across {len(FEEDS)} feeds.",
        flush=True,
    )

    save_static_feeds(articles)
    pushed_count = push_to_supabase(articles)
    post_telegram_top_headline(articles)

    os.makedirs("data", exist_ok=True)
    summary_path = "data/worker_summary.json"
    summary_data = {
        "timestamp": datetime.now(WAT_TZ).isoformat(),
        "bookmaker": BOOKMAKER_NAME,
        "articles_fetched": len(articles),
        "supabase_upserted": pushed_count,
        "feeds_processed": len(FEEDS),
    }
    with open(summary_path, "w", encoding="utf-8") as sf:
        json.dump(summary_data, sf, indent=2)
    print(
        f"[{datetime.now(WAT_TZ)}] Worker run completed successfully. Summary saved to {summary_path}.",
        flush=True,
    )


if __name__ == "__main__":
    main()
