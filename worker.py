import os
import re
import json
import html
import hashlib
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

import requests
import feedparser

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
    "football", "soccer", "premier league", "champions league", "europa league",
    "la liga", "serie a", "bundesliga", "ligue 1", "mls", "world cup",
    "transfer", "goal", "striker", "midfielder", "goalkeeper", "manager",
    "fc ", " arsenal", "chelsea", "liverpool", "manchester", "real madrid",
    "barcelona", "juventus", "bayern", "psg", "super eagles",
)

NON_SOCCER_SPORTS_KEYWORDS = (
    "darts", "snooker", "golf", "tennis", "cricket", "rugby", "boxing",
    "ufc", "formula 1", "f1", "nba", "nfl", "mlb", "nhl",
)

JUNK_IMAGE_PATTERN = re.compile(
    r"(logo|favicon|sprite|icon|avatar|badge|blank|spacer|pixel|1x1|placeholder|default[-_]?thumb|watermark)",
    re.IGNORECASE,
)

HOTLINK_OR_HTTP_PATTERN = re.compile(
    r"(^http://|\.ir/|tehrantimes\.com|mehrnews\.com|rt\.com|presstv\.ir)",
    re.IGNORECASE,
)

BBC_WIDTH_RE = re.compile(
    r"(ichef\.bbci\.co\.uk/(?:ace/standard|news)/)\d+/",
    re.IGNORECASE,
)

OG_IMAGE_META_RE = re.compile(
    r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\'](https?://[^"\']+)["\']',
    re.IGNORECASE,
)

OG_IMAGE_CONTENT_FIRST_RE = re.compile(
    r'<meta[^>]+content=["\'](https?://[^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']',
    re.IGNORECASE,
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


RAW_SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    or os.environ.get("SUPABASE_KEY", "").strip()
    or os.environ.get("SUPABASE_ANON_KEY", "").strip()
)
SUPABASE_TABLE = os.environ.get("SUPABASE_NEWS_TABLE", "").strip()
BOOKMAKER_NAME = os.environ.get("BOOKMAKER_NAME", "DTP Global").strip() or "DTP Global"

TWELVEDATA_API_KEY = os.environ.get("TWELVEDATA_API_KEY", "").strip()
MARKETS_JSON_PATH = (
    os.environ.get("MARKETS_JSON_PATH", "data/markets.json").strip()
    or "data/markets.json"
)
MARKET_SYMBOLS = [
    ("SPY", "S&P 500 ETF"),
    ("QQQ", "Nasdaq 100"),
    ("DIA", "Dow ETF"),
    ("NVDA", "NVIDIA"),
    ("AAPL", "Apple"),
    ("EUR/USD", "EUR/USD"),
]

WEATHER_JSON_PATH = (
    os.environ.get("WEATHER_JSON_PATH", "data/weather.json").strip()
    or "data/weather.json"
)
WEATHER_LOCATIONS = [
    ("Lagos", "NG", 6.5244, 3.3792),
    ("Abuja", "NG", 9.0765, 7.3986),
    ("London", "UK", 51.5072, -0.1276),
    ("New York", "US", 40.7128, -74.0060),
]

LIVE_TV_JSON_PATH = (
    os.environ.get("LIVE_TV_JSON_PATH", "data/live_tv.json").strip()
    or "data/live_tv.json"
)
LIVE_TV_FALLBACK_ID = os.environ.get("LIVE_TV_FALLBACK_ID", "D4WODdR5VsM").strip() or "D4WODdR5VsM"

US_BREAKING_CHANNELS = [
    ("ABC News", "UCBi2mrWuNuyYy4gbM6fU18Q"),
    ("CBS News", "UC8p1vwRIWpg6htbUW4D8oXQ"),
    ("NBC News", "UCeY0bbntWzzVIaj2z3QigXg"),
]

US_BREAKING_KEYWORDS = (
    "breaking",
    "live",
    "special report",
    "press briefing",
    "white house",
    "congress",
    "senate",
    "supreme court",
    "developing",
    "alert",
    "us ",
    "u.s.",
)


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
SHARE_PAGES_DIR = "s"

FEEDS = [
    {"url": "https://rss.punchng.com/v1/category/latest_news", "source": "Punch NG", "lane": "trending", "region": "NG"},
    {"url": "https://pmnewsnigeria.com/feed/", "source": "P.M. News", "lane": "breaking", "region": "NG"},
    {"url": "https://feeds.npr.org/1001/rss.xml", "source": "NPR News", "lane": "trending", "region": "US"},
    {"url": "https://www.cbsnews.com/latest/rss/main", "source": "CBS News", "lane": "breaking", "region": "US"},
    {"url": "https://www.cnbc.com/id/100003114/device/rss/rss.html", "source": "CNBC US", "lane": "trending", "region": "US"},
    {"url": "https://www.pbs.org/newshour/feeds/rss/headlines", "source": "PBS NewsHour", "lane": "breaking", "region": "US"},
    {"url": "https://abcnews.go.com/abcnews/topstories", "source": "ABC News US", "lane": "breaking", "region": "US"},
    {"url": "https://feeds.bbci.co.uk/news/uk/rss.xml", "source": "BBC News UK", "lane": "trending", "region": "UK"},
    {"url": "https://feeds.skynews.com/feeds/rss/uk.xml", "source": "Sky News UK", "lane": "breaking", "region": "UK"},
    {"url": "https://www.politico.eu/feed/", "source": "Politico Europe", "lane": "trending", "region": "EU"},
    {"url": "https://feeds.bbci.co.uk/news/world/europe/rss.xml", "source": "BBC Europe", "lane": "breaking", "region": "EU"},
    {"url": "https://www.themoscowtimes.com/rss/news", "source": "The Moscow Times", "lane": "breaking", "region": "RU"},
    {"url": "https://tass.com/rss/v2.xml", "source": "TASS", "lane": "breaking", "region": "RU"},
    {"url": "https://www.tehrantimes.com/rss", "source": "Tehran Times", "lane": "breaking", "region": "IR"},
    {"url": "https://en.mehrnews.com/rss", "source": "Mehr News", "lane": "breaking", "region": "IR"},
    {"url": "https://www.jpost.com/rss/rssfeedsisraelnews.aspx", "source": "The Jerusalem Post", "lane": "breaking", "region": "IL"},
    {"url": "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", "source": "BBC Middle East", "lane": "breaking", "region": "IL"},
    {"url": "https://www.abc.net.au/news/feed/45910/rss.xml", "source": "ABC News Australia", "lane": "trending", "region": "AU"},
    {"url": "https://feeds.bbci.co.uk/sport/football/rss.xml", "source": "BBC Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://www.skysports.com/rss/0,20514,11095,00.xml", "source": "Sky Sports Football", "lane": "football", "region": "GLOBAL"},
    {"url": "https://feeds.bbci.co.uk/sport/rss.xml", "source": "BBC Sport", "lane": "football", "region": "GLOBAL"},
    {"url": "https://techcrunch.com/feed/", "source": "TechCrunch", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://www.theverge.com/rss/index.xml", "source": "The Verge", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://feeds.businessinsider.com/custom/all", "source": "Business Insider", "lane": "trending", "region": "GLOBAL"},
    {"url": "https://feeds.bbci.co.uk/news/world/rss.xml", "source": "BBC World", "lane": "trending", "region": "GLOBAL"},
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


def is_clean_article_image_url(url: str) -> bool:
    u = (url or "").strip()
    if not u.startswith(("http://", "https://")):
        return False
    if u.endswith("/logo.jpg"):
        return False
    if JUNK_IMAGE_PATTERN.search(u):
        return False
    return True


def sanitize_share_image_url(raw_url: str, width: int = 1200) -> str:
    default_img = f"{SITE_BASE_URL}/logo.jpg"
    if not is_clean_article_image_url(raw_url):
        return default_img
    clean = BBC_WIDTH_RE.sub(r"\g<1>1024/", raw_url.strip())
    if HOTLINK_OR_HTTP_PATTERN.search(clean):
        stripped = re.sub(r"^https?://", "", clean, flags=re.IGNORECASE)
        return f"https://wsrv.nl/?url={urllib.parse.quote(stripped, safe='')}&w={width}&output=jpg"
    return re.sub(r"^http://", "https://", clean, flags=re.IGNORECASE)


def extract_image_url(entry) -> str:
    for attr in ("media_content", "media_thumbnail"):
        items = getattr(entry, attr, None) or []
        if isinstance(items, list) and items:
            url = items[0].get("url") if isinstance(items[0], dict) else getattr(items[0], "url", "")
            if url and is_clean_article_image_url(str(url)):
                return str(url).strip()
    links = getattr(entry, "links", None) or []
    for lnk in links:
        href = lnk.get("href", "") if isinstance(lnk, dict) else getattr(lnk, "href", "")
        rel = lnk.get("rel", "") if isinstance(lnk, dict) else getattr(lnk, "rel", "")
        mime = (lnk.get("type", "") if isinstance(lnk, dict) else getattr(lnk, "type", "")).lower()
        if href and ("image" in mime or rel == "enclosure") and is_clean_article_image_url(str(href)):
            return str(href).strip()
    blob = f"{getattr(entry, 'summary', '')} {getattr(entry, 'description', '')}"
    for match in re.finditer(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', blob, flags=re.IGNORECASE):
        candidate = match.group(1).strip()
        if is_clean_article_image_url(candidate):
            return candidate
    return ""


def fetch_article_og_image(article_url: str, timeout: int = 10) -> str:
    u = (article_url or "").strip()
    if not u.startswith(("http://", "https://")):
        return ""
    try:
        resp = requests.get(u, headers=RSS_HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code != 200 or not resp.text:
            return ""
        head_slice = resp.text[:100000]
        for pattern in (OG_IMAGE_META_RE, OG_IMAGE_CONTENT_FIRST_RE):
            match = pattern.search(head_slice)
            if match:
                candidate = html.unescape(match.group(1)).strip()
                if candidate.startswith("//"):
                    candidate = "https:" + candidate
                elif candidate.startswith("/"):
                    candidate = urllib.parse.urljoin(u, candidate)
                if is_clean_article_image_url(candidate):
                    return candidate
    except Exception:
        return ""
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
    raw_summary = getattr(entry, "summary", "") or getattr(entry, "description", "") or title
    summary = clean_text(raw_summary, max_len=240) or title
    source = entry.get("_source", "DTP Global")
    lane = resolve_lane(entry.get("_lane", "trending"), title, summary, link)
    region = (entry.get("_region", "GLOBAL") or "GLOBAL").upper()
    if region in ("USA", "U.S.", "UNITED STATES"):
        region = "US"
    image_url = extract_image_url(entry)
    published_at = parse_published_iso(entry)

    digest_basis = f"{link or title}|{source}|{region}"
    digest_hex = hashlib.sha256(digest_basis.encode("utf-8")).hexdigest()
    article_id = (
        f"{digest_hex[0:8]}-{digest_hex[8:12]}-{digest_hex[12:16]}-"
        f"{digest_hex[16:20]}-{digest_hex[20:32]}"
    )
    share_url = f"{SITE_BASE_URL}/{SHARE_PAGES_DIR}/{article_id}.html"

    return {
        "id": article_id, "status": "published", "title": title, "summary": summary,
        "source_name": source, "source_url": link, "share_url": share_url,
        "media_url": image_url, "media_type": "image" if image_url else "none",
        "feed_lane": lane, "region": region, "is_pinned": False, "likes_count": 0,
        "created_at": published_at, "url": link, "image_url": image_url,
        "source": source, "lane": lane, "published_at": published_at,
    }


def enrich_missing_article_images(articles: list, max_fetches: int = 120) -> int:
    fetched = 0
    for item in articles:
        if fetched >= max_fetches:
            break
        current_img = (item.get("media_url") or item.get("image_url") or "").strip()
        if is_clean_article_image_url(current_img):
            continue
        src_url = (item.get("source_url") or item.get("url") or "").strip()
        if not src_url:
            continue
        fetched += 1
        scraped_img = fetch_article_og_image(src_url)
        if scraped_img and is_clean_article_image_url(scraped_img):
            item["media_url"] = scraped_img
            item["image_url"] = scraped_img
            item["media_type"] = "image"
    return fetched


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
    enrich_missing_article_images(all_articles, max_fetches=120)
    return all_articles


def _load_cached_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _is_us_breaking_title(title: str) -> bool:
    t = (title or "").lower()
    return any(k in t for k in US_BREAKING_KEYWORDS)


def _get_latest_us_breaking_video(channel_name: str, channel_id: str):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    resp = requests.get(url, headers=RSS_HEADERS, timeout=12)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }
    entries = root.findall("atom:entry", ns)
    fallback_item = None

    for entry in entries:
        vid_el = entry.find("yt:videoId", ns)
        title_el = entry.find("atom:title", ns)
        pub_el = entry.find("atom:published", ns)
        if vid_el is None or not vid_el.text:
            continue
        video_id = vid_el.text.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            continue
        title = clean_text((title_el.text or "US Breaking News").strip(), max_len=160) if title_el is not None else "US Breaking News"
        item = {
            "video_id": video_id,
            "title": title,
            "source": channel_name,
            "published_at": (pub_el.text or "").strip() if pub_el is not None else "",
            "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if fallback_item is None:
            fallback_item = item
        if _is_us_breaking_title(title):
            return item

    return fallback_item


def update_live_tv_snapshot() -> dict:
    """Sync latest US breaking YouTube feed into data/live_tv.json with safe fallback."""
    os.makedirs(os.path.dirname(LIVE_TV_JSON_PATH) or "data", exist_ok=True)
    cached = _load_cached_json(LIVE_TV_JSON_PATH)
    picked = None

    for name, cid in US_BREAKING_CHANNELS:
        try:
            item = _get_latest_us_breaking_video(name, cid)
            if item:
                picked = item
                break
        except Exception as exc:
            print(f"[WARN] Live TV feed failed for {name}: {exc}", flush=True)
            continue

    if not picked:
        cached_vid = str(cached.get("video_id") or "").strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", cached_vid):
            picked = {
                "video_id": cached_vid,
                "title": str(cached.get("title") or "US Breaking News Updates"),
                "source": str(cached.get("source") or "US Breaking TV"),
                "published_at": str(cached.get("published_at") or ""),
                "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        else:
            picked = {
                "video_id": LIVE_TV_FALLBACK_ID,
                "title": "US Breaking News Updates",
                "source": "US Breaking TV",
                "published_at": "",
                "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }

    with open(LIVE_TV_JSON_PATH, "w", encoding="utf-8") as fh:
        json.dump(picked, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"[INFO] Live TV snapshot: {picked['source']} ({picked['video_id']}) -> {LIVE_TV_JSON_PATH}", flush=True)
    return picked


def update_markets_snapshot() -> dict:
    os.makedirs(os.path.dirname(MARKETS_JSON_PATH) or "data", exist_ok=True)
    cached = _load_cached_json(MARKETS_JSON_PATH)
    cached_items = {
        str(row.get("symbol") or "").upper(): row
        for row in (cached.get("items") or [])
        if isinstance(row, dict) and row.get("symbol")
    }

    items = []
    live_updates = 0
    if TWELVEDATA_API_KEY:
        symbols_csv = ",".join(sym for sym, _ in MARKET_SYMBOLS)
        try:
            resp = requests.get(
                "https://api.twelvedata.com/quote",
                params={"symbol": symbols_csv, "apikey": TWELVEDATA_API_KEY},
                timeout=12,
            )
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, dict) and "symbol" in payload:
                payload = {payload["symbol"]: payload}
            for sym, label in MARKET_SYMBOLS:
                row = payload.get(sym) if isinstance(payload, dict) else None
                if isinstance(row, dict) and row.get("close") is not None:
                    try:
                        price = round(float(row["close"]), 4 if "/" in sym else 2)
                        pct = round(float(row.get("percent_change") or 0.0), 2)
                        items.append({"symbol": sym, "label": label, "price": price, "percent_change": pct, "source": "twelvedata"})
                        live_updates += 1
                        continue
                    except Exception:
                        pass
                if sym in cached_items:
                    items.append(cached_items[sym])
        except Exception as exc:
            print(f"[WARN] Markets fetch failed, keeping cached snapshot: {exc}", flush=True)
            for sym, _ in MARKET_SYMBOLS:
                if sym in cached_items:
                    items.append(cached_items[sym])
    else:
        for sym, _ in MARKET_SYMBOLS:
            if sym in cached_items:
                items.append(cached_items[sym])

    snapshot = {
        "updated_at": datetime.now(WAT_TZ).isoformat(),
        "provider": "twelvedata" if live_updates else (cached.get("provider") or "cache"),
        "status": "delayed_live" if live_updates else ("cached_fallback" if items else "unavailable"),
        "note": "Delayed market snapshot for editorial context only.",
        "items": items,
    }
    if items or not cached:
        with open(MARKETS_JSON_PATH, "w", encoding="utf-8") as fh:
            json.dump(snapshot, fh, ensure_ascii=False, indent=2)
        print(f"[INFO] Wrote {len(items)} market items to {MARKETS_JSON_PATH} (live={live_updates}).", flush=True)
    return snapshot


def update_weather_snapshot() -> dict:
    """Fetch weather into data/weather.json via Open-Meteo with safe cached fallback."""
    os.makedirs(os.path.dirname(WEATHER_JSON_PATH) or "data", exist_ok=True)
    cached = _load_cached_json(WEATHER_JSON_PATH)
    cached_by_city = {
        str(row.get("city") or "").lower(): row
        for row in (cached.get("locations") or [])
        if isinstance(row, dict) and row.get("city")
    }

    locations = []
    live_updates = 0
    for city, region, lat, lon in WEATHER_LOCATIONS:
        try:
            resp = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,weather_code,wind_speed_10m",
                    "timezone": "auto",
                },
                timeout=12,
            )
            resp.raise_for_status()
            cur = (resp.json() or {}).get("current") or {}
            if "temperature_2m" in cur:
                locations.append({
                    "city": city,
                    "region": region,
                    "temp_c": cur.get("temperature_2m"),
                    "weather_code": cur.get("weather_code"),
                    "wind_kmh": cur.get("wind_speed_10m"),
                    "source": "open-meteo",
                })
                live_updates += 1
                continue
        except Exception as exc:
            print(f"[WARN] Weather fetch failed for {city}: {exc}", flush=True)
        if city.lower() in cached_by_city:
            locations.append(cached_by_city[city.lower()])

    now_iso = datetime.now(WAT_TZ).isoformat()
    snapshot = {
        "updated_at": now_iso,
        "provider": "open-meteo" if live_updates else (cached.get("provider") or "cache"),
        "status": "live" if live_updates == len(WEATHER_LOCATIONS) else ("partial" if live_updates else "cached_fallback"),
        "live_locations": live_updates,
        "locations": locations,
    }
    if locations or not cached:
        with open(WEATHER_JSON_PATH, "w", encoding="utf-8") as fh:
            json.dump(snapshot, fh, ensure_ascii=False, indent=2)
    print(
        f"[INFO] Weather snapshot: live={live_updates}/{len(WEATHER_LOCATIONS)} -> {WEATHER_JSON_PATH}",
        flush=True,
    )
    return snapshot


def generate_share_pages(articles: list, max_pages: int = 250, max_age_days: int = 7) -> int:
    os.makedirs(SHARE_PAGES_DIR, exist_ok=True)
    written = 0
    active_filenames = set()

    for item in articles[:max_pages]:
        art_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(item.get("id") or ""))
        if not art_id:
            continue

        title_plain = clean_text(item.get("title") or "DTP Global Story", max_len=120)
        desc_plain = clean_text(item.get("summary") or title_plain, max_len=180)
        og_img = sanitize_share_image_url(item.get("media_url") or item.get("image_url") or "", width=1200)
        target_app_url = f"{SITE_BASE_URL}/?post={urllib.parse.quote(art_id)}"
        page_url = f"{SITE_BASE_URL}/{SHARE_PAGES_DIR}/{art_id}.html"

        share_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title_plain)} — DTP Global</title>
  <meta name="description" content="{html.escape(desc_plain, quote=True)}" />
  <link rel="canonical" href="{html.escape(page_url, quote=True)}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="DTP Global" />
  <meta property="og:title" content="{html.escape(title_plain, quote=True)}" />
  <meta property="og:description" content="{html.escape(desc_plain, quote=True)}" />
  <meta property="og:url" content="{html.escape(page_url, quote=True)}" />
  <meta property="og:image" content="{html.escape(og_img, quote=True)}" />
  <script>
    if (!/bot|facebookexternalhit|facebot|twitterbot|linkedinbot|whatsapp|telegrambot/i.test(navigator.userAgent)) {{
      window.location.replace({json.dumps(target_app_url)});
    }}
  </script>
</head>
<body style="background:#0b0f14;color:#f3f6fa;font-family:sans-serif;padding:24px;">
  <p>Opening story on DTP Global... <a href="{html.escape(target_app_url, quote=True)}" style="color:#58a6ff;">Continue</a></p>
</body>
</html>
"""
        filename = f"{art_id}.html"
        out_path = os.path.join(SHARE_PAGES_DIR, filename)
        try:
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(share_html)
            written += 1
            active_filenames.add(filename)
        except Exception as exc:
            print(f"[WARN] Could not write share page {out_path}: {exc}", flush=True)

    cutoff_ts = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).timestamp()
    for existing in os.listdir(SHARE_PAGES_DIR):
        if existing.endswith(".html") and existing not in active_filenames:
            existing_path = os.path.join(SHARE_PAGES_DIR, existing)
            try:
                if os.path.getmtime(existing_path) < cutoff_ts:
                    os.remove(existing_path)
            except OSError:
                pass

    print(f"[INFO] Generated {written} social share pages in '{SHARE_PAGES_DIR}/'.", flush=True)
    return written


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
        "id", "status", "title", "summary", "source_name", "source_url",
        "media_url", "media_type", "feed_lane", "region", "is_pinned",
        "likes_count", "created_at",
    }

    seen_urls = set()
    rows = []
    skipped_no_media = 0
    for item in articles:
        src_url = (item.get("source_url") or "").strip()
        if not src_url or src_url in seen_urls:
            continue
        seen_urls.add(src_url)
        clean_media = item.get("media_url") if is_clean_article_image_url(item.get("media_url") or "") else ""
        if not clean_media:
            skipped_no_media += 1
            continue
        row = {k: v for k, v in item.items() if k in feed_posts_columns}
        row["media_url"] = clean_media
        row["media_type"] = "image"
        rows.append(row)
        if len(rows) >= 160:
            break

    if not rows:
        return 0

    for conflict_col in ("source_url", "id"):
        endpoint = f"{SUPABASE_URL}/rest/v1/{target_table}?on_conflict={conflict_col}"
        try:
            resp = requests.post(endpoint, headers=headers, json=rows, timeout=15)
            if resp.status_code in (200, 201, 204):
                print(f"[INFO] Upserted {len(rows)} articles into Supabase table '{target_table}' (on_conflict={conflict_col}).", flush=True)
                return len(rows)
            if "42P10" in resp.text and conflict_col == "source_url":
                continue
            print(f"[WARN] Supabase upsert to '{target_table}' returned HTTP {resp.status_code}: {resp.text[:300]}", flush=True)
            break
        except Exception as exc:
            print(f"[WARN] Supabase request error for '{target_table}': {exc}", flush=True)
            break
    return 0


def main():
    print(f"[{datetime.now(WAT_TZ)}] Starting DTP Global Worker execution (Bookmaker: {BOOKMAKER_NAME})...", flush=True)
    articles = get_all_rss_articles()
    print(f"[{datetime.now(WAT_TZ)}] Fetched {len(articles)} unique articles across {len(FEEDS)} feeds.", flush=True)

    save_static_feeds(articles)
    live_tv = update_live_tv_snapshot()
    markets = update_markets_snapshot()
    weather = update_weather_snapshot()
    share_count = generate_share_pages(articles, max_pages=250, max_age_days=7)
    pushed_count = push_to_supabase(articles)

    os.makedirs("data", exist_ok=True)
    summary_path = "data/worker_summary.json"
    summary_data = {
        "timestamp": datetime.now(WAT_TZ).isoformat(),
        "bookmaker": BOOKMAKER_NAME,
        "articles_fetched": len(articles),
        "live_tv_video_id": live_tv.get("video_id"),
        "live_tv_source": live_tv.get("source"),
        "markets_items": len(markets.get("items") or []),
        "weather_status": weather.get("status"),
        "weather_live_locations": weather.get("live_locations"),
        "weather_updated_at": weather.get("updated_at"),
        "share_pages_generated": share_count,
        "supabase_upserted": pushed_count,
        "feeds_processed": len(FEEDS),
    }
    with open(summary_path, "w", encoding="utf-8") as sf:
        json.dump(summary_data, sf, indent=2)
    print(f"[{datetime.now(WAT_TZ)}] Worker run completed successfully. Summary saved to {summary_path}.", flush=True)


if __name__ == "__main__":
    main()
