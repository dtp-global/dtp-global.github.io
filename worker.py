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
        "application/rss+xml,application/atom+xml,application/xml;q=0.9,"
        "text/xml;q=0.8,*/*;q=0.7"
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
SUPABASE_TABLE = (
    os.environ.get("SUPABASE_NEWS_TABLE", "").strip()
    or os.environ.get("SUPABASE_TABLE", "").strip()
    or "articles"
)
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
    os.environ.get("LIVE_TV_OUT_PATH", os.environ.get("LIVE_TV_JSON_PATH", "data/live_tv.json")).strip()
    or "data/live_tv.json"
)
LIVE_TV_FALLBACK_ID = (
    os.environ.get("LIVE_TV_FALLBACK_ID", "D4WODdR5VsM").strip() or "D4WODdR5VsM"
)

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
SHARE_PAGES_DIR = (os.environ.get("SHARE_PAGES_DIR", "s").strip().strip("/") or "s")
GENERATE_SHARE_PAGES = os.environ.get("GENERATE_SHARE_PAGES", "0").strip().lower() in ("1", "true", "yes")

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


def build_share_page_url(article_id: str) -> str:
    clean_id = urllib.parse.quote(str(article_id).strip())
    return f"{SITE_BASE_URL}/{SHARE_PAGES_DIR}/{clean_id}.html"


def build_post_share_url(article_id: str) -> str:
    clean_id = urllib.parse.quote(str(article_id).strip())
    if GENERATE_SHARE_PAGES:
        return build_share_page_url(clean_id)
    return f"{SITE_BASE_URL}/?post={clean_id}"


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
    share_url = build_post_share_url(article_id)

    return {
        "id": article_id, "status": "published", "title": title, "summary": summary,
        "source_name": source, "source_url": link, "share_url": share_url,
        "media_url": image_url, "media_type": "image" if image_url else "none",
        "feed_lane": lane, "region": region, "is_pinned": False, "likes_count": 0,
        "created_at": published_at, "url": link, "image_url": image_url,
        "source": source, "lane": lane, "published_at": published_at,
    }


def write_share_pages(articles: list, out_dir: str = SHARE_PAGES_DIR, limit: int = 200) -> int:
    if not GENERATE_SHARE_PAGES or not articles:
        return 0
    os.makedirs(out_dir, exist_ok=True)
    written = 0
    for item in articles[:limit]:
        article_id = str(item.get("id") or "").strip()
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", article_id):
            continue
        share_url = build_share_page_url(article_id)
        target_url = f"{SITE_BASE_URL}/?post={urllib.parse.quote(article_id)}"
        share_url_attr = html.escape(share_url, quote=True)
        target_url_attr = html.escape(target_url, quote=True)
        title = html.escape(item.get("title") or "DTP Global Breaking Update", quote=True)
        summary = html.escape(item.get("summary") or "Real-time US breaking news and updates.", quote=True)
        img = html.escape(
            sanitize_share_image_url(item.get("media_url") or item.get("image_url") or ""),
            quote=True,
        )
        page_html = (
            "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"/>"
            f"<title>{title} — DTP Global</title>"
            f"<link rel=\"canonical\" href=\"{share_url_attr}\"/>"
            "<meta property=\"og:type\" content=\"article\"/>"
            "<meta property=\"og:site_name\" content=\"DTP Global\"/>"
            "<meta property=\"og:locale\" content=\"en_US\"/>"
            f"<meta property=\"og:title\" content=\"{title}\"/>"
            f"<meta property=\"og:description\" content=\"{summary}\"/>"
            f"<meta property=\"og:url\" content=\"{share_url_attr}\"/>"
            f"<meta property=\"og:image\" content=\"{img}\"/>"
            f"<meta property=\"og:image:secure_url\" content=\"{img}\"/>"
            f"<meta property=\"og:image:type\" content=\"image/jpeg\"/>"
            f"<meta property=\"og:image:alt\" content=\"{title}\"/>"
            "<meta name=\"twitter:card\" content=\"summary_large_image\"/>"
            f"<meta name=\"twitter:url\" content=\"{share_url_attr}\"/>"
            f"<meta name=\"twitter:title\" content=\"{title}\"/>"
            f"<meta name=\"twitter:description\" content=\"{summary}\"/>"
            f"<meta name=\"twitter:image\" content=\"{img}\"/>"
            f"<script>window.location.replace({json.dumps(target_url)});</script>"
            f"</head><body><p>Redirecting to <a href=\"{target_url_attr}\">{title}</a>...</p></body></html>\n"
        )
        with open(os.path.join(out_dir, f"{article_id}.html"), "w", encoding="utf-8") as fh:
            fh.write(page_html)
        written += 1
    print(f"[INFO] Wrote {written} static share pages -> {out_dir}/", flush=True)
    return written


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


def write_news_snapshot(articles: list, out_path: str = "data/news.json") -> None:
    os.makedirs(os.path.dirname(out_path) or "data", exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(articles),
        "articles": articles[:200],
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"[INFO] Wrote {len(payload['articles'])} news items -> {out_path}", flush=True)


def upsert_articles_to_supabase(articles: list) -> int:
    if not SUPABASE_URL or not SUPABASE_KEY or not articles:
        print("[WARN] Skipping Supabase upsert (missing URL/KEY or 0 articles).", flush=True)
        return 0

    endpoint = f"{SUPABASE_URL}/rest/v1/{SUPABASE_TABLE}?on_conflict=id"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }

    rows = [
        {
            "id": a["id"],
            "status": a["status"],
            "title": a["title"],
            "summary": a["summary"],
            "source_name": a["source_name"],
            "source_url": a["source_url"],
            "share_url": build_post_share_url(a["id"]),
            "media_url": a["media_url"],
            "media_type": a["media_type"],
            "feed_lane": a["feed_lane"],
            "region": a["region"],
            "is_pinned": a["is_pinned"],
            "created_at": a["created_at"],
        }
        for a in articles[:250]
    ]

    include_feed_lane = True
    upserted = 0
    chunk_size = 50

    for i in range(0, len(rows), chunk_size):
        chunk = rows[i : i + chunk_size]
        payload = (
            chunk
            if include_feed_lane
            else [{k: v for k, v in r.items() if k != "feed_lane"} for r in chunk]
        )
        try:
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=20)
            if resp.status_code in (200, 201, 204):
                upserted += len(payload)
                continue

            if include_feed_lane and resp.status_code == 400 and "feed_lane" in resp.text:
                include_feed_lane = False
                fallback_payload = [{k: v for k, v in r.items() if k != "feed_lane"} for r in chunk]
                retry = requests.post(endpoint, headers=headers, json=fallback_payload, timeout=20)
                if retry.status_code in (200, 201, 204):
                    upserted += len(fallback_payload)
                    print(
                        f"[WARN] Dropped 'feed_lane' for Supabase upserts after PGRST204 (chunk {i // chunk_size} OK).",
                        flush=True,
                    )
                    continue
                resp = retry

            print(
                f"[WARN] Supabase upsert chunk {i // chunk_size} status {resp.status_code}: {resp.text[:240]}",
                flush=True,
            )
        except Exception as exc:
            print(f"[WARN] Supabase upsert chunk {i // chunk_size} failed: {exc}", flush=True)

    print(f"[INFO] Supabase upsert completed: {upserted}/{len(rows)} rows", flush=True)
    return upserted


def _load_cached_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _is_valid_video_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", (value or "").strip()))


def _payload_without_updated_at(obj: dict) -> dict:
    return {k: v for k, v in (obj or {}).items() if k != "updated_at"}


def _is_us_breaking_title(title: str) -> bool:
    t = (title or "").lower()
    return any(k in t for k in US_BREAKING_KEYWORDS)


def _is_shorts_entry(entry, ns: dict) -> bool:
    for link_el in entry.findall("atom:link", ns):
        href = (link_el.attrib.get("href") or "").lower()
        if "/shorts/" in href:
            return True
    return False


def _get_channel_breaking_videos(channel_name: str, channel_id: str, limit: int = 2) -> list:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    resp = requests.get(url, headers=RSS_HEADERS, timeout=12)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }

    breaking_items = []
    fallback_items = []

    for entry in root.findall("atom:entry", ns):
        if _is_shorts_entry(entry, ns):
            continue
        vid_el = entry.find("yt:videoId", ns)
        title_el = entry.find("atom:title", ns)
        pub_el = entry.find("atom:published", ns)
        if vid_el is None or not vid_el.text:
            continue
        video_id = vid_el.text.strip()
        if not _is_valid_video_id(video_id):
            continue
        title = (
            clean_text((title_el.text or "US Breaking News").strip(), max_len=160)
            if title_el is not None
            else "US Breaking News"
        )
        item = {
            "video_id": video_id,
            "title": title,
            "source": channel_name,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "published_at": (pub_el.text or "").strip() if pub_el is not None else "",
        }
        fallback_items.append(item)
        if _is_us_breaking_title(title):
            breaking_items.append(item)

    chosen = breaking_items or fallback_items
    return chosen[:limit]


def update_live_tv_snapshot() -> dict:
    """Sync rotating US breaking YouTube feeds into data/live_tv.json with idempotent fallback."""
    os.makedirs(os.path.dirname(LIVE_TV_JSON_PATH) or "data", exist_ok=True)
    cached = _load_cached_json(LIVE_TV_JSON_PATH)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    collected = []
    seen_ids = set()

    for name, cid in US_BREAKING_CHANNELS:
        try:
            for item in _get_channel_breaking_videos(name, cid, limit=2):
                vid = item["video_id"]
                if vid not in seen_ids:
                    seen_ids.add(vid)
                    collected.append(item)
        except Exception as exc:
            print(f"[WARN] Live TV feed failed for {name}: {exc}", flush=True)
            continue

    fallback_vid = (
        LIVE_TV_FALLBACK_ID
        if _is_valid_video_id(LIVE_TV_FALLBACK_ID)
        else "D4WODdR5VsM"
    )
    fallback_item = {
        "video_id": fallback_vid,
        "title": "US Breaking News Updates",
        "source": "DTP Global",
        "url": f"https://www.youtube.com/watch?v={fallback_vid}",
        "published_at": "",
    }

    if not collected:
        cached_items = cached.get("items") if isinstance(cached.get("items"), list) else []
        for item in cached_items:
            vid = str((item or {}).get("video_id") or "").strip()
            if _is_valid_video_id(vid) and vid not in seen_ids:
                seen_ids.add(vid)
                collected.append({
                    "video_id": vid,
                    "title": str(item.get("title") or "US Breaking News Updates"),
                    "source": str(item.get("source") or "US Breaking TV"),
                    "url": str(item.get("url") or f"https://www.youtube.com/watch?v={vid}"),
                    "published_at": str(item.get("published_at") or ""),
                })

    if fallback_vid not in seen_ids:
        collected.append(fallback_item)

    primary = collected[0]
    candidate_payload = {
        **primary,
        "items": collected[:6],
    }

    if _payload_without_updated_at(cached) != candidate_payload:
        final_payload = {**candidate_payload, "updated_at": now_iso}
        with open(LIVE_TV_JSON_PATH, "w", encoding="utf-8") as fh:
            json.dump(final_payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(
            f"[INFO] Live TV snapshot updated ({len(candidate_payload['items'])} items): "
            f"{primary['source']} ({primary['video_id']}) -> {LIVE_TV_JSON_PATH}",
            flush=True,
        )
        return final_payload

    print(
        f"[INFO] Live TV snapshot unchanged ({len(candidate_payload['items'])} items): "
        f"{primary['source']} ({primary['video_id']}) -> {LIVE_TV_JSON_PATH}",
        flush=True,
    )
    return {**candidate_payload, "updated_at": str(cached.get("updated_at") or now_iso)}


def main() -> None:
    print("[INFO] Fetching RSS articles...", flush=True)
    articles = get_all_rss_articles()
    print(f"[INFO] Collected {len(articles)} unique articles.", flush=True)
    write_news_snapshot(articles, "data/news.json")
    write_share_pages(articles, SHARE_PAGES_DIR)
    upsert_articles_to_supabase(articles)
    update_live_tv_snapshot()


if __name__ == "__main__":
    main()
