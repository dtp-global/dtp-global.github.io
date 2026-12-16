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
    {"url": "https://feeds.bbci.co.uk/news/world/rss.xml", "source": "BBC World", "lane": "breaking", "region": "GLOBAL"},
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

FALLBACK_BANNER_POOLS = {
    "NG": [
        "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1577948000111-9c970dfe3743?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1526778548025-fa2f459cd5c1?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "US": [
        "https://images.unsplash.com/photo-1501466044931-62695aada8e9?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1485871981521-5b1fd3805eee?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1534430480872-3498386e7856?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "UK": [
        "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1529655683826-aba9b3e77383?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1486299267070-83823f5448dd?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "EU": [
        "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1499856871958-5b9627545d1a?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1519677100203-a0e668c92439?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "RU": [
        "https://images.unsplash.com/photo-1513326738677-b964603b136d?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1520106212299-d99c443e4568?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1547448415-e9f5b28e570d?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "IR": [
        "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1578895101408-1a36b834405b?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "IL": [
        "https://images.unsplash.com/photo-1544967082-d9d25d867d66?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1552423314-cf29ab68ad73?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1518684079-3c830dcef090?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "AU": [
        "https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1523482580672-f109ba8cb9be?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "GLOBAL": [
        "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1504711434969-e33886168f5c?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "breaking": [
        "https://images.unsplash.com/photo-1504711434969-e33886168f5c?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1495020689067-958852a7765e?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1585829365295-ab7cd400c167?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "trending": [
        "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "football": [
        "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
    "betting": [
        "https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&h=630&q=85",
        "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&h=630&q=85",
    ],
}

_USED_BATCH_MEDIA: set[str] = set()

REGION_LABELS = {
    "NG": "🇳🇬 Nigeria",
    "US": "🇺🇸 US",
    "UK": "🇬🇧 UK",
    "EU": "🇪🇺 Europe",
    "RU": "🇷🇺 Russia",
    "IR": "🇮🇷 Iran",
    "IL": "🇮🇱 Israel",
    "AU": "🇦🇺 Australia",
    "GLOBAL": "🌍 Global",
}

BAD_MEDIA_TOKENS = (
    "logo",
    "favicon",
    "sprite",
    "placeholder",
    "default-image",
    "punch-logo",
    "pm-news",
    "1x1",
    "lh3.googleusercontent.com",
)

HOTLINK_PROXY_HOSTS = (
    ".ir/",
    "tehrantimes.com",
    "mehrnews.com",
)

HEADERS_SB = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

HEADERS_HTTP = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 13; SM-G998B) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
    ),
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

MEDIA_FETCH_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}


def sb_rest_url(path_and_query: str) -> str:
    clean_rel = path_and_query.lstrip("/")
    return f"{SUPABASE_URL}/rest/v1/{clean_rel}"


def is_usable_media_url(url: str) -> bool:
    u = (url or "").strip()
    if not u.startswith(("https://", "http://")):
        return False
    low = u.lower()
    if any(token in low for token in BAD_MEDIA_TOKENS):
        return False
    return True


def proxy_if_hotlink_restricted(url: str) -> str:
    u = (url or "").strip()
    if not u.startswith(("https://", "http://")):
        return u
    low = u.lower()
    if u.startswith("http://") or any(host in low for host in HOTLINK_PROXY_HOSTS):
        stripped = re.sub(r"^https?://", "", u)
        return f"https://wsrv.nl/?url={urllib.parse.quote(stripped, safe='/:?&=%')}&w=800&output=webp"
    return u


def clean_text(raw: str, max_len: int = 320) -> str:
    if not raw:
        return ""
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(raw)))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def plain_social_text(raw_html_or_text: str, max_len: int = 2000) -> str:
    if not raw_html_or_text:
        return ""
    text = html.unescape(re.sub(r"<[^>]+>", "", str(raw_html_or_text)))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def build_x_tweet_text(caption: str, link_url: str = "") -> str:
    clean_full = plain_social_text(caption, max_len=275)
    target_link = (link_url or "").strip()
    if not target_link or target_link in clean_full:
        return clean_full

    lines = [ln.strip() for ln in clean_full.splitlines() if ln.strip()]
    head = lines[0] if lines else "DTP Global Update"
    body_line = lines[1] if len(lines) > 1 else ""
    suffix = f"\n\n{target_link}"
    budget = max(40, 275 - len(suffix))
    snippet = f"{head} — {body_line}".strip(" —")
    if len(snippet) > budget:
        snippet = snippet[: budget - 1].rstrip() + "…"
    return f"{snippet}{suffix}"


def detect_lane(title: str, summary: str, default_lane: str) -> str:
    hay = f"{title} {summary}".lower()
    if re.search(
        r"\b(football|soccer|premier league|champions league|arsenal|chelsea|man utd|liverpool|barcelona|real madrid|super eagles|afcon|fifa|uefa|goal|transfer)\b",
        hay,
    ):
        return "football"
    if re.search(r"\b(breaking|urgent|just in|alert|exclusive|confirmed)\b", hay):
        return "breaking"
    return default_lane


def get_fallback_banner(lane: str, region: str, seed_text: str = "") -> str:
    if lane in ("football", "betting"):
        pool = FALLBACK_BANNER_POOLS[lane]
    elif region in FALLBACK_BANNER_POOLS:
        pool = FALLBACK_BANNER_POOLS[region]
    else:
        pool = FALLBACK_BANNER_POOLS.get(lane, FALLBACK_BANNER_POOLS["trending"])

    digest = int(hashlib.sha256((seed_text or f"{lane}:{region}").encode("utf-8")).hexdigest(), 16)
    start_idx = digest % len(pool)
    for offset in range(len(pool)):
        candidate = pool[(start_idx + offset) % len(pool)]
        if candidate not in _USED_BATCH_MEDIA:
            _USED_BATCH_MEDIA.add(candidate)
            return candidate
    return pool[start_idx]


def pick_best_image_url(media_url: str, media_type: str, lane: str, region: str, seed_text: str = "") -> str:
    u = (media_url or "").strip()
    if (
        is_usable_media_url(u)
        and (media_type or "").lower() != "video"
        and not re.search(r"\.(mp4|webm|mov)(\?|$)", u, re.I)
    ):
        return proxy_if_hotlink_restricted(u)
    return get_fallback_banner(lane, region, seed_text=seed_text)


# === DTP INDICATOR PEAK WINDOW PUSH ALERTS ===
DTP_INDICATOR_PEAK_HOURS_WAT = {
    "x": {8, 12, 18, 19},
    "facebook": {9, 12, 18, 19},
    "linkedin": {8, 9, 12},
    "whatsapp": {7, 8, 12, 13, 19, 20},
}


def send_dtp_indicator_push_alerts() -> None:
    if not (SUPABASE_URL and SUPABASE_KEY and VAPID_PRIVATE_KEY):
        return

    try:
        from pywebpush import webpush, WebPushException
    except ImportError:
        return

    now_wat = datetime.now(WAT_TZ)
    hour = now_wat.hour
    active_plats = [p for p, hours in DTP_INDICATOR_PEAK_HOURS_WAT.items() if hour in hours]
    if not active_plats:
        return

    try:
        r = requests.get(
            sb_rest_url("push_subscriptions?alert_type=eq.dtp_indicator&select=*"),
            headers=HEADERS_SB,
            timeout=15,
        )
        if not r.ok:
            return
        rows = r.json() or []
    except Exception as e:
        print(f"[DTP-IND] Subscriber query error: {e}")
        return

    payload = json.dumps({
        "title": "DTP Indicator — Peak Posting Window!",
        "body": f"{', '.join(p.upper() for p in active_plats)} peak reach active at {hour:02d}:00 WAT.",
        "url": "./#dtpIndicatorSection",
    })

    for row in rows:
        endpoint = (row.get("endpoint") or "").strip()
        p256dh = (row.get("p256dh") or "").strip()
        auth = (row.get("auth") or "").strip()
        if not (endpoint and p256dh and auth):
            continue

        sub_info = {
            "endpoint": endpoint,
            "keys": {"p256dh": p256dh, "auth": auth},
        }
        try:
            webpush(
                subscription_info=sub_info,
                data=payload,
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims={"sub": VAPID_CLAIMS_EMAIL},
            )
        except WebPushException as e:
            print(f"[DTP-IND] WebPush warning: {e}")
        except Exception as e:
            print(f"[DTP-IND] Push send error: {e}")


# === AUTOMATED TEMU MARKETPLACE SYNC, OG DEAL PAGES & SOCIAL BROADCAST ===
def export_temu_deal_pages(products: list[dict], promo_code: str, deals_dir: str = "deals") -> None:
    os.makedirs(deals_dir, exist_ok=True)
    for item in products:
        pid = re.sub(r"[^a-zA-Z0-9_-]", "", str(item.get("id") or "deal")) or "deal"
        title = clean_text(item.get("title") or "Temu Deal", max_len=140)
        price = clean_text(item.get("price") or "", max_len=24)
        img = (item.get("image") or "").strip()
        aff_url = (item.get("affiliate_url") or TEMU_DEFAULT_LINK).strip()
        page_url = f"{SITE_BASE_URL}/{deals_dir}/{pid}.html"

        safe_title = html.escape(f"{title} — {price} | DTP Deals" if price else title, quote=True)
        safe_desc = html.escape(
            f"Shop {title} on Temu. New app users: search code {promo_code} for extra bundle savings.",
            quote=True,
        )
        safe_img = html.escape(img, quote=True)
        safe_url = html.escape(page_url, quote=True)
        safe_aff = html.escape(aff_url, quote=True)

        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <link rel="canonical" href="{safe_url}" />
  <meta property="og:type" content="product" />
  <meta property="og:site_name" content="DTP Global Marketplace" />
  <meta property="og:title" content="{safe_title}" />
  <meta property="og:description" content="{safe_desc}" />
  <meta property="og:image" content="{safe_img}" />
  <meta property="og:image:secure_url" content="{safe_img}" />
  <meta property="og:url" content="{safe_url}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{safe_title}" />
  <meta name="twitter:description" content="{safe_desc}" />
  <meta name="twitter:image" content="{safe_img}" />
  <meta http-equiv="refresh" content="1;url={safe_aff}" />
</head>
<body style="background:#0b0f14;color:#f3f6fa;font-family:system-ui,sans-serif;padding:24px;text-align:center;">
  <h2>{html.escape(title)}</h2>
  <img src="{safe_img}" alt="{safe_title}" style="max-width:360px;width:100%;border-radius:12px;" />
  <p style="margin-top:14px;">Redirecting to deal... <a href="{safe_aff}" style="color:#ff8c24;">Tap here if not redirected</a></p>
</body>
</html>
"""
        with open(os.path.join(deals_dir, f"{pid}.html"), "w", encoding="utf-8") as f:
            f.write(page_html)


def _normalize_temu_product(raw: dict, index: int) -> dict | None:
    active_val = str(raw.get("active", "yes")).strip().lower()
    if active_val in ("no", "false", "0", "off", "draft"):
        return None

    title = clean_text(raw.get("title") or raw.get("name") or "", max_len=140)
    aff_url = (raw.get("affiliate_url") or raw.get("url") or raw.get("link") or TEMU_DEFAULT_LINK).strip()
    if not title or not aff_url.startswith("https://"):
        return None

    raw_img = (raw.get("image") or raw.get("image_url") or raw.get("img") or "").strip()
    safe_img = raw_img if raw_img.startswith("https://") else get_fallback_banner("trending", "GLOBAL", title)
    clean_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(raw.get("id") or f"tm-{index + 1:02d}")) or f"tm-{index + 1:02d}"

    return {
        "id": clean_id,
        "category": clean_text(raw.get("category") or "Trending", max_len=40),
        "title": title,
        "price": clean_text(raw.get("price") or "", max_len=24),
        "old_price": clean_text(raw.get("old_price") or "", max_len=24),
        "badge": clean_text(raw.get("badge") or "DEAL", max_len=20),
        "image": safe_img,
        "affiliate_url": aff_url,
    }


def _load_temu_products_from_sheet(csv_url: str) -> tuple[list[dict], dict | None]:
    resp = requests.get(csv_url, headers=HEADERS_HTTP, timeout=20, allow_redirects=True)
    resp.raise_for_status()
    lines = resp.text.splitlines()
    reader = csv.DictReader(lines)

    products = []
    promo_override = None
    for idx, row in enumerate(reader):
        if not row:
            continue
        norm_row = {str(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        if norm_row.get("promo_code") and not promo_override:
            promo_override = {
                "code": clean_text(norm_row["promo_code"], max_len=30),
                "headline": clean_text(norm_row.get("promo_headline") or "DTP Marketplace — Trending Global Deals", max_len=120),
                "subtext": clean_text(
                    norm_row.get("promo_subtext")
                    or f"Ships across US, UK, Europe, Australia & Nigeria. New Temu app users: search code {TEMU_PROMO_CODE} or visit {TEMU_DEFAULT_LINK} within 1 hour of download.",
                    max_len=240,
                ),
            }
        prod = _normalize_temu_product(norm_row, idx)
        if prod:
            products.append(prod)

    return products, promo_override


def _load_temu_products_from_master(master_path: str) -> tuple[list[dict], dict | None]:
    if not os.path.exists(master_path):
        return [], None
    with open(master_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_list = data.get("products") if isinstance(data, dict) else (data if isinstance(data, list) else [])
    promo = data.get("promo_banner") if isinstance(data, dict) and isinstance(data.get("promo_banner"), dict) else None
    products = []
    for idx, item in enumerate(raw_list or []):
        if isinstance(item, dict):
            prod = _normalize_temu_product(item, idx)
            if prod:
                products.append(prod)
    return products, promo


def sync_temu_marketplace() -> dict | None:
    products: list[dict] = []
    promo_banner = None
    source_label = "none"

    if TEMU_SHEET_CSV_URL.startswith("https://"):
        try:
            products, promo_banner = _load_temu_products_from_sheet(TEMU_SHEET_CSV_URL)
            if products:
                source_label = "google_sheet_csv"
        except Exception as e:
            print(f"[TEMU] Google Sheet CSV fetch failed: {e}")

    if not products:
        try:
            products, promo_banner = _load_temu_products_from_master(TEMU_MASTER_JSON_PATH)
            if products:
                source_label = "master_json"
        except Exception as e:
            print(f"[TEMU] Master catalog load failed: {e}")

    if not products:
        print("[TEMU] No master products found yet; keeping existing storefront data.")
        return None

    today_wat = datetime.now(WAT_TZ).strftime("%Y-%m-%d")
    rng = random.Random(f"dtp-temu-{today_wat}")
    shuffled = list(products)
    rng.shuffle(shuffled)
    rotated = shuffled[: min(len(shuffled), TEMU_ROTATE_LIMIT)]

    banner_payload = promo_banner or {
        "code": TEMU_PROMO_CODE,
        "headline": "DTP Marketplace — Trending Global Deals",
        "subtext": f"Ships across US, UK, Europe, Australia & Nigeria. New Temu app users: search code {TEMU_PROMO_CODE} or visit {TEMU_DEFAULT_LINK} within 1 hour of download.",
    }

    payload = {
        "updated_at": today_wat,
        "source": source_label,
        "total_catalog_items": len(products),
        "promo_banner": banner_payload,
        "products": rotated,
    }

    out_dir = os.path.dirname(TEMU_PRODUCTS_JSON_PATH)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(TEMU_PRODUCTS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    export_temu_deal_pages(rotated, str(banner_payload.get("code") or TEMU_PROMO_CODE))

    print(
        f"[TEMU] Synced {len(rotated)}/{len(products)} deals into {TEMU_PRODUCTS_JSON_PATH} "
        f"via {source_label} & generated deal OG pages."
    )
    return payload


def _should_post_temu_to_telegram(now_utc: datetime) -> bool:
    if TEMU_TG_DEAL_INTERVAL_HOURS <= 0:
        return True
    try:
        if os.path.exists(TEMU_TG_STATE_PATH):
            with open(TEMU_TG_STATE_PATH, encoding="utf-8") as f:
                raw_ts = f.read().strip()
            last_dt = datetime.fromisoformat(raw_ts)
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            if (now_utc - last_dt) < timedelta(hours=TEMU_TG_DEAL_INTERVAL_HOURS):
                return False
    except Exception as e:
        print(f"[TEMU-TG] State check warning: {e}")
    return True


def _record_temu_tg_post(now_utc: datetime) -> None:
    try:
        parent = os.path.dirname(TEMU_TG_STATE_PATH)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(TEMU_TG_STATE_PATH, "w", encoding="utf-8") as f:
            f.write(now_utc.isoformat() + "\n")
    except Exception as e:
        print(f"[TEMU-TG] State write warning: {e}")


def broadcast_temu_deal_to_telegram(catalog_payload: dict | None) -> None:
    if not catalog_payload:
        return
    products = catalog_payload.get("products") or []
    if not products:
        return

    now_utc = datetime.now(timezone.utc)
    if not _should_post_temu_to_telegram(now_utc):
        print("[TEMU-SOCIAL] Skipping deal broadcast; interval not elapsed yet.")
        return

    banner = catalog_payload.get("promo_banner") or {}
    promo_code = html.escape(str(banner.get("code") or TEMU_PROMO_CODE))
    today_wat = datetime.now(WAT_TZ).strftime("%Y-%m-%d")
    idx = int(hashlib.sha256(today_wat.encode("utf-8")).hexdigest(), 16) % len(products)
    item = products[idx]

    pid = re.sub(r"[^a-zA-Z0-9_-]", "", str(item.get("id") or "deal")) or "deal"
    title = html.escape(str(item.get("title") or "Temu Deal"))
    category = html.escape(str(item.get("category") or "Deals"))
    price = html.escape(str(item.get("price") or ""))
    old_price = html.escape(str(item.get("old_price") or ""))
    aff_url = str(item.get("affiliate_url") or TEMU_DEFAULT_LINK).strip()
    share_deal_url = f"{SITE_BASE_URL}/deals/{pid}.html"
    img_url = str(item.get("image") or "").strip()

    price_line = f"💵 Price: <b>{price}</b>" if price else ""
    if price and old_price:
        price_line = f"💵 Price: <b>{price}</b> <s>{old_price}</s>"

    caption_lines = [
        f"🛍️🔥 <b>TEMU DEAL OF THE DAY ({category})</b>",
        f"<b>{title}</b>",
    ]
    if price_line:
        caption_lines.append(price_line)
    caption_lines.extend([
        f"🎟️ New app users: search <code>{promo_code}</code> for extra offers",
        f"🔗 Claim Deal: {html.escape(aff_url)}",
    ])
    caption = "\n".join(caption_lines)

    tg_ok, _ = send_telegram_raw(caption, photo_url=img_url, parse_mode="HTML")
    fb_ok, li_ok, x_ok = broadcast_to_social_targets(caption, img_url, link_url=share_deal_url)

    if tg_ok or fb_ok or li_ok or x_ok:
        _record_temu_tg_post(now_utc)
        print(
            f"[TEMU-SOCIAL] Posted featured deal ({pid}) "
            f"(tg={tg_ok}, fb={fb_ok}, li={li_ok}, x={x_ok})."
        )


def build_post_slug(title: str, post_id: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", (title or "news").lower()).strip("-")
    short_id = re.sub(r"[^a-zA-Z0-9]", "", str(post_id or ""))[:8] or "post"
    return f"{clean[:60].rstrip('-')}-{short_id}"


def get_post_live_url(post: dict) -> str:
    post_id = str((post or {}).get("id") or "").strip()
    if not post_id:
        return SITE_URL
    return f"{SITE_URL}?post={urllib.parse.quote(post_id)}"


def get_post_share_url(post: dict) -> str:
    post_id = str((post or {}).get("id") or "").strip()
    if not post_id:
        return SITE_URL
    title = clean_text((post or {}).get("title") or "DTP Global Update", max_len=160)
    slug = build_post_slug(title, post_id)
    return f"{SITE_BASE_URL}/posts/{slug}.html"


def export_static_post_page(post: dict, posts_dir: str = "posts") -> str:
    post_id = str((post or {}).get("id") or "").strip()
    if not post_id:
        return SITE_URL

    os.makedirs(posts_dir, exist_ok=True)
    title = clean_text((post or {}).get("title") or "DTP Global Update", max_len=160)
    summary = clean_text(
        (post or {}).get("summary") or "Latest breaking news, trending stories, and football on DTP Global.",
        max_len=200,
    )
    lane = (post or {}).get("feed_lane") or "trending"
    region = (post or {}).get("region") or "GLOBAL"
    og_image = pick_best_image_url(
        (post or {}).get("media_url") or "",
        (post or {}).get("media_type") or "image",
        lane,
        region,
        seed_text=title,
    )

    slug = build_post_slug(title, post_id)
    share_url = f"{SITE_BASE_URL}/posts/{slug}.html"
    feed_url = get_post_live_url(post)

    safe_title = html.escape(title, quote=True)
    safe_desc = html.escape(summary, quote=True)
    safe_img = html.escape(og_image, quote=True)
    safe_share = html.escape(share_url, quote=True)
    safe_feed = html.escape(feed_url, quote=True)

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title} | DTP Global</title>
  <meta name="description" content="{safe_desc}" />
  <link rel="canonical" href="{safe_share}" />

  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="DTP Global" />
  <meta property="og:title" content="{safe_title}" />
  <meta property="og:description" content="{safe_desc}" />
  <meta property="og:image" content="{safe_img}" />
  <meta property="og:image:secure_url" content="{safe_img}" />
  <meta property="og:url" content="{safe_share}" />

  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{safe_title}" />
  <meta name="twitter:description" content="{safe_desc}" />
  <meta name="twitter:image" content="{safe_img}" />
</head>
<body style="background:#0b0f14;color:#f3f6fa;font-family:system-ui,sans-serif;padding:24px;max-width:660px;margin:0 auto;">
  <p style="font-size:0.85rem;color:#8b98a9;margin-bottom:8px;">DTP Global</p>
  <h1 style="font-size:1.4rem;line-height:1.35;margin-bottom:12px;">{html.escape(title)}</h1>
  <img src="{safe_img}" alt="{safe_title}" style="width:100%;max-height:360px;object-fit:cover;border-radius:10px;margin-bottom:14px;" />
  <p style="color:#cbd5e1;line-height:1.55;margin-bottom:18px;">{html.escape(summary)}</p>
  <p><a href="{safe_feed}" style="color:#58a6ff;font-weight:600;">Read full discussion on DTP Global →</a></p>
</body>
</html>
"""
    out_path = os.path.join(posts_dir, f"{slug}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page_html)

    return share_url


def _is_valid_real_image(content: bytes) -> bool:
    # Hotlink-blocked responses from news sites often return tiny 1x1 pixels or HTML
    if not content or len(content) < 1500:
        return False
    head_lower = content[:256].lower()
    if b"<html" in head_lower or b"<!doctype" in head_lower:
        return False
    return True


def _download_photo_bytes(url: str) -> tuple[bytes | None, str, str]:
    u = (url or "").strip()
    if not u.startswith(("https://", "http://")):
        return None, "photo.jpg", "image/jpeg"

    candidates = [u]
    proxied = proxy_if_hotlink_restricted(u)
    if proxied != u:
        candidates = [proxied, u]

    for target in candidates:
        try:
            resp = requests.get(target, headers=MEDIA_FETCH_HEADERS, timeout=15, allow_redirects=True)
            if not resp.ok or not _is_valid_real_image(resp.content):
                continue
            if len(resp.content) > 9_500_000:
                continue

            ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if "png" in ctype or target.lower().endswith(".png"):
                return resp.content, "photo.png", "image/png"
            if "webp" in ctype or "output=webp" in target.lower() or target.lower().endswith(".webp"):
                return resp.content, "photo.webp", "image/webp"
            if ctype.startswith("image/") or resp.content[:2] == b"\xff\xd8" or resp.content[:8] == b"\x89PNG\r\n\x1a\n":
                return resp.content, "photo.jpg", "image/jpeg"
        except Exception as e:
            print(f"[TG] Photo download error ({target[:80]}): {e}")
    return None, "photo.jpg", "image/jpeg"


def _extract_tg_message_id(resp) -> int | None:
    try:
        payload = resp.json() if resp and resp.text else {}
        msg_id = (payload.get("result") or {}).get("message_id")
        return int(msg_id) if msg_id is not None else None
    except Exception:
        return None


def pin_telegram_message(message_id: int | None) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID or not message_id:
        return False
    base_tg = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
    try:
        r = requests.post(
            f"{base_tg}/pinChatMessage",
            data={
                "chat_id": TELEGRAM_CHANNEL_ID,
                "message_id": int(message_id),
                "disable_notification": False,
            },
            timeout=15,
        )
        if r.ok:
            print(f"[TG] Pinned winning message_id={message_id} in {TELEGRAM_CHANNEL_ID}")
            return True
        print(f"[TG] pinChatMessage failed ({r.status_code}): {r.text[:220]}")
        return False
    except Exception as e:
        print(f"[TG] Pin error: {e}")
        return False


def _send_tg_photo_with_upload(
    base_tg: str, caption: str, photo_url: str, parse_mode: str = ""
) -> tuple[bool, int | None]:
    img_bytes, filename, mime_type = _download_photo_bytes(photo_url)
    if img_bytes:
        data = {"chat_id": TELEGRAM_CHANNEL_ID, "caption": caption[:1020]}
        if parse_mode:
            data["parse_mode"] = parse_mode
        r = requests.post(
            f"{base_tg}/sendPhoto",
            data=data,
            files={"photo": (filename, img_bytes, mime_type)},
            timeout=25,
        )
        if r.ok:
            return True, _extract_tg_message_id(r)
        print(f"[TG] multipart sendPhoto failed ({r.status_code}): {r.text[:220]}")

    safe_url = proxy_if_hotlink_restricted(photo_url)
    if safe_url.startswith("https://"):
        data_url = {"chat_id": TELEGRAM_CHANNEL_ID, "photo": safe_url, "caption": caption[:1020]}
        if parse_mode:
            data_url["parse_mode"] = parse_mode
        r_url = requests.post(
            f"{base_tg}/sendPhoto",
            data=data_url,
            timeout=20,
        )
        if r_url.ok:
            return True, _extract_tg_message_id(r_url)
        print(f"[TG] url sendPhoto failed ({r_url.status_code}): {r_url.text[:220]}")
    return False, None


def send_telegram_raw(caption: str, photo_url: str = "", parse_mode: str = "") -> tuple[bool, int | None]:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID:
        print("[TG] Credentials not configured; skipping.")
        return False, None

    base_tg = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
    try:
        if photo_url.startswith(("https://", "http://")) and len(caption) <= 1020:
            sent_photo, msg_id = _send_tg_photo_with_upload(base_tg, caption, photo_url, parse_mode=parse_mode)
            if sent_photo:
                return True, msg_id

        msg_data = {
            "chat_id": TELEGRAM_CHANNEL_ID,
            "text": caption,
            "disable_web_page_preview": False,
        }
        if parse_mode:
            msg_data["parse_mode"] = parse_mode
        r = requests.post(
            f"{base_tg}/sendMessage",
            data=msg_data,
            timeout=15,
        )
        if r.ok:
            return True, _extract_tg_message_id(r)
        print(f"[TG] sendMessage failed ({r.status_code}): {r.text[:220]}")
        return False, None
    except Exception as e:
        print(f"[TG] Raw send error: {e}")
        return False, None


def post_to_facebook(caption: str, image_url: str = "", link_url: str = "") -> bool:
    if not FB_PAGE_ID or not FB_PAGE_ACCESS_TOKEN:
        return False

    clean_caption = plain_social_text(caption, max_len=2000)
    raw_photo = proxy_if_hotlink_restricted(image_url) if is_usable_media_url(image_url) else ""
    photo_target = raw_photo if raw_photo.startswith("https://") else get_fallback_banner("trending", "GLOBAL", clean_caption)
    try:
        photo_resp = requests.post(
            f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/photos",
            data={
                "url": photo_target,
                "caption": clean_caption,
                "access_token": FB_PAGE_ACCESS_TOKEN,
            },
            timeout=25,
        )
        data = photo_resp.json() if photo_resp.text else {}
        post_id = data.get("post_id") or data.get("id")
        if not photo_resp.ok or not post_id:
            print(f"[FB] Publish failed ({photo_resp.status_code}): {str(data)[:240]}")
            return False

        if link_url:
            comment_resp = requests.post(
                f"https://graph.facebook.com/v21.0/{post_id}/comments",
                data={
                    "message": f"More details & live updates: {link_url}",
                    "access_token": FB_PAGE_ACCESS_TOKEN,
                },
                timeout=15,
            )
            if not comment_resp.ok:
                print(f"[FB] Link comment warning ({comment_resp.status_code}): {comment_resp.text[:180]}")

        print(f"[FB] Published post {post_id}")
        return True
    except Exception as e:
        print(f"[FB] Publish error: {e}")
        return False


def post_to_linkedin(caption: str, image_url: str = "") -> bool:
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_AUTHOR_URN:
        return False

    clean_caption = plain_social_text(caption, max_len=2900)
    photo_target = image_url.strip() if is_usable_media_url(image_url) else get_fallback_banner("trending", "GLOBAL", clean_caption)
    li_headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    try:
        reg_resp = requests.post(
            "https://api.linkedin.com/v2/assets?action=registerUpload",
            headers=li_headers,
            json={
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": LINKEDIN_AUTHOR_URN,
                    "serviceRelationships": [
                        {
                            "relationshipType": "OWNER",
                            "identifier": "urn:li:userGeneratedContent",
                        }
                    ],
                }
            },
            timeout=20,
        )
        if not reg_resp.ok:
            print(f"[LI] registerUpload failed ({reg_resp.status_code}): {reg_resp.text[:220]}")
            return False

        reg_data = reg_resp.json()
        upload_mech = (
            reg_data.get("value", {})
            .get("uploadMechanism", {})
            .get("com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {})
        )
        upload_url = upload_mech.get("uploadUrl")
        asset_urn = reg_data.get("value", {}).get("asset")
        if not upload_url or not asset_urn:
            print("[LI] Missing uploadUrl or asset URN in registerUpload response.")
            return False

        img_bytes, _, mime_type = _download_photo_bytes(photo_target)
        if not img_bytes:
            img_bytes, _, mime_type = _download_photo_bytes(get_fallback_banner("trending", "GLOBAL", clean_caption))
        if not img_bytes:
            print("[LI] Could not download image bytes for LinkedIn upload.")
            return False

        put_resp = requests.put(
            upload_url,
            data=img_bytes,
            headers={
                "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
                "Content-Type": mime_type,
            },
            timeout=25,
        )
        if not put_resp.ok:
            print(f"[LI] Binary image upload failed ({put_resp.status_code}): {put_resp.text[:220]}")
            return False

        post_resp = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=li_headers,
            json={
                "author": LINKEDIN_AUTHOR_URN,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {"text": clean_caption},
                        "shareMediaCategory": "IMAGE",
                        "media": [
                            {
                                "status": "READY",
                                "media": asset_urn,
                                "title": {"text": "DTP Global Update"},
                            }
                        ],
                    }
                },
                "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
            },
            timeout=20,
        )
        if not post_resp.ok:
            print(f"[LI] ugcPosts failed ({post_resp.status_code}): {post_resp.text[:220]}")
            return False

        post_id = post_resp.headers.get("x-restli-id") or (post_resp.json() if post_resp.text else {}).get("id", "")
        print(f"[LI] Published image post {post_id}")
        return True
    except Exception as e:
        print(f"[LI] Publish error: {e}")
        return False


def post_to_x(caption: str, image_url: str = "", link_url: str = "") -> bool:
    if not (X_API_KEY and X_API_SECRET and X_ACCESS_TOKEN and X_ACCESS_SECRET):
        return False

    photo_target = image_url.strip() if is_usable_media_url(image_url) else get_fallback_banner("trending", "GLOBAL", caption)
    auth = OAuth1(X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET)

    try:
        img_bytes, filename, mime_type = _download_photo_bytes(photo_target)
        if not img_bytes:
            img_bytes, filename, mime_type = _download_photo_bytes(get_fallback_banner("trending", "GLOBAL", caption))
        if not img_bytes:
            print("[X] Could not download image bytes for X media upload.")
            return False

        media_resp = requests.post(
            "https://api.x.com/2/media/upload",
            auth=auth,
            files={"media": (filename, img_bytes, mime_type)},
            timeout=25,
        )
        if not media_resp.ok:
            print(f"[X] Media upload failed ({media_resp.status_code}): {media_resp.text[:220]}")
            return False

        media_json = media_resp.json() or {}
        media_id = media_json.get("media_id_string") or (media_json.get("data") or {}).get("id")
        if not media_id:
            print("[X] Missing media_id in upload response.")
            return False

        tweet_text = build_x_tweet_text(caption, link_url=link_url)
        tweet_resp = requests.post(
            "https://api.x.com/2/tweets",
            auth=auth,
            headers={"Content-Type": "application/json"},
            json={
                "text": tweet_text,
                "media": {"media_ids": [str(media_id)]},
            },
            timeout=20,
        )
        if not tweet_resp.ok:
            print(f"[X] Tweet create failed ({tweet_resp.status_code}): {tweet_resp.text[:220]}")
            return False

        tweet_id = ((tweet_resp.json() or {}).get("data") or {}).get("id", "")
        print(f"[X] Published tweet {tweet_id} with media {media_id}")
        return True
    except Exception as e:
        print(f"[X] Publish error: {e}")
        return False


def broadcast_to_social_targets(caption: str, image_url: str, link_url: str = "") -> tuple[bool, bool, bool]:
    fb_ok = post_to_facebook(caption, image_url, link_url)
    li_ok = post_to_linkedin(caption, image_url)
    x_ok = post_to_x(caption, image_url, link_url=link_url)
    return fb_ok, li_ok, x_ok


def american_to_decimal(ml) -> float:
    try:
        val = float(str(ml).replace("+", "").strip())
        if val > 0:
            return round(1.0 + (val / 100.0), 2)
        if val < 0:
            return round(1.0 + (100.0 / abs(val)), 2)
    except Exception:
        pass
    return 0.0


def fetch_espn_events_for_date(date_yyyymmdd: str) -> list[dict]:
    events_out = []
    for league_code, league_name in SOCCER_LEAGUES:
        url = (
            f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league_code}/scoreboard"
            f"?dates={date_yyyymmdd}"
        )
        try:
            resp = requests.get(url, headers=HEADERS_HTTP, timeout=10)
            if not resp.ok:
                continue
            data = resp.json()
            for ev in data.get("events", []):
                comp = (ev.get("competitions") or [{}])[0]
                competitors = comp.get("competitors") or []
                if len(competitors) < 2:
                    continue

                home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
                away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

                home_name = home.get("team", {}).get("shortDisplayName") or home.get("team", {}).get("displayName", "Home")
                away_name = away.get("team", {}).get("shortDisplayName") or away.get("team", {}).get("displayName", "Away")

                status_obj = comp.get("status", {}).get("type", {})
                state = status_obj.get("state", "pre")
                completed = bool(status_obj.get("completed", False))

                try:
                    home_score = int(home.get("score", 0))
                    away_score = int(away.get("score", 0))
                except Exception:
                    home_score, away_score = 0, 0

                home_dec, away_dec, draw_dec = 0.0, 0.0, 0.0
                odds_list = comp.get("odds") or []
                if odds_list:
                    o0 = odds_list[0]
                    ml_home = (o0.get("homeTeamOdds") or {}).get("moneyLine")
                    ml_away = (o0.get("awayTeamOdds") or {}).get("moneyLine")
                    ml_draw = (o0.get("drawOdds") or {}).get("moneyLine")
                    home_dec = american_to_decimal(ml_home)
                    away_dec = american_to_decimal(ml_away)
                    draw_dec = american_to_decimal(ml_draw)

                kickoff_iso = ev.get("date", "")
                kickoff_wat = "Today"
                try:
                    dt_utc = datetime.fromisoformat(kickoff_iso.replace("Z", "+00:00"))
                    kickoff_wat = dt_utc.astimezone(WAT_TZ).strftime("%H:%M WAT")
                except Exception:
                    pass

                events_out.append({
                    "event_id": str(ev.get("id")),
                    "league_code": league_code,
                    "league": league_name,
                    "home": home_name,
                    "away": away_name,
                    "kickoff_wat": kickoff_wat,
                    "state": state,
                    "completed": completed,
                    "home_score": home_score,
                    "away_score": away_score,
                    "home_dec": home_dec,
                    "away_dec": away_dec,
                    "draw_dec": draw_dec,
                })
        except Exception as e:
            print(f"ESPN scoreboard skip ({league_code}): {e}")
    return events_out


def build_daily_slip_legs(events: list[dict], max_legs: int = 4) -> list[dict]:
    upcoming = [e for e in events if e["state"] == "pre"]
    if not upcoming:
        return []

    small_bankers = []
    big_boosters = []

    for ev in upcoming:
        h_odds = ev["home_dec"]
        a_odds = ev["away_dec"]

        if 1.25 <= h_odds <= 1.68:
            small_bankers.append((h_odds, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "SAFE BANKER",
                "pick_code": "HOME_WIN",
                "pick_label": f"{ev['home']} Win (1)",
                "odds": h_odds,
                "result": "pending",
                "final_score": "",
            }))
        elif 1.25 <= a_odds <= 1.68:
            small_bankers.append((a_odds, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "SAFE BANKER",
                "pick_code": "AWAY_WIN",
                "pick_label": f"{ev['away']} Win (2)",
                "odds": a_odds,
                "result": "pending",
                "final_score": "",
            }))
        elif 1.70 <= h_odds <= 2.15:
            dc_odd = round(max(1.24, h_odds * 0.68), 2)
            small_bankers.append((dc_odd, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "SAFE BANKER",
                "pick_code": "HOME_OR_DRAW",
                "pick_label": f"{ev['home']} Win or Draw (1X)",
                "odds": dc_odd,
                "result": "pending",
                "final_score": "",
            }))

        if 1.85 <= h_odds <= 3.10:
            big_boosters.append((h_odds, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "BIG VALUE",
                "pick_code": "HOME_WIN",
                "pick_label": f"{ev['home']} Straight Win (1)",
                "odds": h_odds,
                "result": "pending",
                "final_score": "",
            }))
        elif 1.95 <= a_odds <= 3.10:
            big_boosters.append((a_odds, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "BIG VALUE",
                "pick_code": "AWAY_WIN",
                "pick_label": f"{ev['away']} Straight Win (2)",
                "odds": a_odds,
                "result": "pending",
                "final_score": "",
            }))
        elif h_odds == 0.0 and a_odds == 0.0:
            small_bankers.append((1.30, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "SAFE BANKER",
                "pick_code": "OVER_1_5",
                "pick_label": "Over 1.5 Goals",
                "odds": 1.30,
                "result": "pending",
                "final_score": "",
            }))
            big_boosters.append((1.95, {
                "event_id": ev["event_id"],
                "league_code": ev["league_code"],
                "league": ev["league"],
                "match": f"{ev['home']} vs {ev['away']}",
                "home": ev["home"],
                "away": ev["away"],
                "kickoff_wat": ev["kickoff_wat"],
                "tier": "BIG VALUE",
                "pick_code": "OVER_2_5",
                "pick_label": "Over 2.5 Goals",
                "odds": 1.95,
                "result": "pending",
                "final_score": "",
            }))

    small_bankers.sort(key=lambda x: x[0])
    big_boosters.sort(key=lambda x: x[0], reverse=True)

    selected = []
    used_ids = set()

    for _, leg in small_bankers:
        if leg["event_id"] not in used_ids and len(selected) < 2:
            selected.append(leg)
            used_ids.add(leg["event_id"])

    for _, leg in big_boosters:
        if leg["event_id"] not in used_ids and len(selected) < max_legs:
            selected.append(leg)
            used_ids.add(leg["event_id"])

    for _, leg in small_bankers:
        if leg["event_id"] not in used_ids and len(selected) < max_legs:
            selected.append(leg)
            used_ids.add(leg["event_id"])

    return selected


def evaluate_leg_result(leg: dict, ev: dict) -> str:
    hs = ev["home_score"]
    as_ = ev["away_score"]
    total_goals = hs + as_
    code = leg.get("pick_code")

    if code == "HOME_WIN":
        return "won" if hs > as_ else "lost"
    if code == "AWAY_WIN":
        return "won" if as_ > hs else "lost"
    if code == "HOME_OR_DRAW":
        return "won" if hs >= as_ else "lost"
    if code == "AWAY_OR_DRAW":
        return "won" if as_ >= hs else "lost"
    if code == "OVER_1_5":
        return "won" if total_goals >= 2 else "lost"
    if code == "OVER_2_5":
        return "won" if total_goals >= 3 else "lost"
    if code == "GG":
        return "won" if (hs >= 1 and as_ >= 1) else "lost"
    return "lost"


def write_smart_combo_slip_json(
    slip_date_str: str,
    legs: list[dict],
    total_odds: float,
    status: str = "active",
    won_count: int | None = None,
    bookmaker: str = BOOKMAKER_NAME,
    json_path: str = SMART_SLIP_JSON_PATH,
) -> None:
    parent = os.path.dirname(json_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    payload = {
        "title": "DTP GLOBAL SMART COMBO SLIP",
        "slip_date": slip_date_str,
        "combined_odds": f"{total_odds:.2f}x",
        "combined_odds_value": round(float(total_odds), 2),
        "mode_label": "Safe Bankers + Big Value",
        "bookmaker_label": clean_text(bookmaker, 60) or "DTP Global",
        "self_book_note": "Self-Book • Pick these selections on your slip",
        "status": status,
        "won_count": won_count,
        "total_legs": len(legs),
        "updated_at": datetime.now(WAT_TZ).isoformat(),
        "legs": [
            {
                "match": str(leg.get("match") or ""),
                "league": str(leg.get("league") or ""),
                "kickoff_wat": str(leg.get("kickoff_wat") or ""),
                "tier": str(leg.get("tier") or "SAFE BANKER"),
                "pick_label": str(leg.get("pick_label") or ""),
                "odds": f"{float(leg.get('odds') or 1.0):.2f}",
                "result": str(leg.get("result") or "pending"),
                "final_score": str(leg.get("final_score") or ""),
            }
            for leg in legs
        ],
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"[SLIP] Wrote {json_path} for {slip_date_str} ({len(legs)} legs, {total_odds:.2f}x).")


def _combo_header_lines(bookmaker: str) -> list[str]:
    clean_bm = html.escape(clean_text(bookmaker, 60) or "DTP Global")
    return [
        f"🏟️ Bookmakers: <b>{clean_bm}</b>",
        "⚡ Self-Book Picks: Select &amp; book these matches directly on your slip",
    ]


def format_daily_slip_post(
    slip_date_str: str,
    legs: list[dict],
    total_odds: float,
    bookmaker: str = BOOKMAKER_NAME,
) -> str:
    lines = [
        f"⚽🔥 <b>DTP GLOBAL SMART COMBO SLIP ({html.escape(slip_date_str)})</b>",
        f"📊 Combined Odds: <b>{total_odds:.2f}x</b> (Safe Bankers + Big Value)",
    ]
    lines.extend(_combo_header_lines(bookmaker))
    lines.append("")

    for idx, leg in enumerate(legs, 1):
        tier_tag = "🛡️" if leg.get("tier") == "SAFE BANKER" else "🚀"
        match_txt = html.escape(str(leg["match"]))
        league_txt = html.escape(str(leg["league"]))
        kickoff_txt = html.escape(str(leg["kickoff_wat"]))
        pick_txt = html.escape(str(leg["pick_label"]))
        lines.append(
            f"{idx}. <b>{match_txt}</b> ({league_txt})\n"
            f"   ⏰ {kickoff_txt} | {tier_tag} {pick_txt} @ <b>{float(leg['odds']):.2f}</b>"
        )

    lines.extend([
        "",
        "🔁 End-of-day verified results drop tonight after full-time!",
        "⚠️ 18+ Only • Stake responsibly.",
    ])
    return "\n".join(lines)


def format_verified_slip_post(
    slip_date_str: str,
    legs: list[dict],
    total_odds: float,
    won_count: int,
    bookmaker: str = BOOKMAKER_NAME,
) -> str:
    all_won = won_count == len(legs)
    header = (
        f"🏆✅ <b>BOOM! VERIFIED WINNING SLIP ({html.escape(slip_date_str)})</b>"
        if all_won
        else f"📋✅ <b>END-OF-DAY VERIFIED SLIP RECAP ({html.escape(slip_date_str)})</b>"
    )
    lines = [
        header,
        f"📈 Slip Result: <b>{won_count}/{len(legs)} Legs Won</b> | Total Odds: <b>{total_odds:.2f}x</b>",
    ]
    lines.extend(_combo_header_lines(bookmaker))
    lines.append("")

    for idx, leg in enumerate(legs, 1):
        icon = "✅ WON" if leg.get("result") == "won" else "❌ LOST"
        score_txt = f" [{html.escape(str(leg['final_score']))}]" if leg.get("final_score") else ""
        match_txt = html.escape(str(leg["match"]))
        pick_txt = html.escape(str(leg["pick_label"]))
        lines.append(
            f"{idx}. <b>{match_txt}</b>{score_txt}\n"
            f"   🎯 {pick_txt} ({float(leg['odds']):.2f}) — <b>{icon}</b>"
        )

    lines.extend([
        "",
        "📌 Pinned when full slip wins so members can spot verified hits fast!"
        if all_won
        else "🔔 Turn on channel notifications so you don't miss tomorrow's slip!",
    ])
    return "\n".join(lines)


def process_daily_betting_slips():
    now_wat = datetime.now(WAT_TZ)
    today_iso = now_wat.strftime("%Y-%m-%d")
    today_compact = now_wat.strftime("%Y%m%d")

    existing_slip = None
    try:
        q = sb_rest_url(f"betting_slips?slip_date=eq.{today_iso}&limit=1")
        r = requests.get(q, headers=HEADERS_SB, timeout=12)
        if r.ok and r.json():
            existing_slip = r.json()[0]
    except Exception as e:
        print(f"betting_slips lookup skipped: {e}")

    if existing_slip and existing_slip.get("legs"):
        ex_legs = existing_slip.get("legs") or []
        ex_odds = float(existing_slip.get("total_odds") or 1.0)
        ex_status = existing_slip.get("status") or "pending"
        ex_won = sum(1 for lg in ex_legs if lg.get("result") == "won") if ex_status != "pending" else None
        write_smart_combo_slip_json(
            today_iso,
            ex_legs,
            ex_odds,
            status=ex_status,
            won_count=ex_won,
            bookmaker=existing_slip.get("bookmaker") or BOOKMAKER_NAME,
        )

    if not existing_slip and now_wat.hour < 21:
        slip_date_label = today_iso
        events = fetch_espn_events_for_date(today_compact)
        legs = build_daily_slip_legs(events, max_legs=4)

        if not legs:
            tomorrow_wat = now_wat + timedelta(days=1)
            tomorrow_events = fetch_espn_events_for_date(tomorrow_wat.strftime("%Y%m%d"))
            legs = build_daily_slip_legs(tomorrow_events, max_legs=4)
            if legs:
                slip_date_label = tomorrow_wat.strftime("%Y-%m-%d")

        if not legs:
            print("No upcoming soccer fixtures available for today's or tomorrow's slip yet.")
            return

        total_odds = 1.0
        for leg in legs:
            total_odds *= float(leg["odds"])
        total_odds = round(total_odds, 2)

        write_smart_combo_slip_json(
            slip_date_label,
            legs,
            total_odds,
            status="active",
            won_count=None,
            bookmaker=BOOKMAKER_NAME,
        )

        caption = format_daily_slip_post(
            slip_date_label,
            legs,
            total_odds,
            bookmaker=BOOKMAKER_NAME,
        )
        banner = get_fallback_banner("betting", "GLOBAL", f"slip-{slip_date_label}")
        tg_ok, _ = send_telegram_raw(caption, banner, parse_mode="HTML")
        fb_ok, li_ok, x_ok = broadcast_to_social_targets(caption, banner)

        if tg_ok or fb_ok or li_ok or x_ok:
            try:
                requests.post(
                    sb_rest_url("betting_slips?on_conflict=slip_date"),
                    headers={**HEADERS_SB, "Prefer": "resolution=merge-duplicates,return=minimal"},
                    json={
                        "slip_date": slip_date_label,
                        "title": f"DTP Global Smart Combo Slip {slip_date_label}",
                        "bookmaker": BOOKMAKER_NAME,
                        "booking_code": "",
                        "total_odds": total_odds,
                        "legs": legs,
                        "status": "pending",
                    },
                    timeout=12,
                )
            except Exception as e:
                print(f"betting_slips save warning: {e}")
            print(
                f"Posted daily Smart Combo slip for {slip_date_label} on {BOOKMAKER_NAME} "
                f"(tg={tg_ok}, fb={fb_ok}, li={li_ok}, x={x_ok})."
            )
        return

    if existing_slip and existing_slip.get("status") == "pending" and now_wat.hour >= 21:
        legs = existing_slip.get("legs") or []
        if not legs:
            return

        events = fetch_espn_events_for_date(today_compact)
        ev_map = {e["event_id"]: e for e in events}

        completed_count = 0
        won_count = 0
        for leg in legs:
            ev = ev_map.get(str(leg.get("event_id")))
            if ev and ev.get("completed"):
                completed_count += 1
                leg["final_score"] = f"{ev['home_score']}-{ev['away_score']}"
                leg["result"] = evaluate_leg_result(leg, ev)
                if leg["result"] == "won":
                    won_count += 1

        if completed_count < len(legs) and now_wat.hour < 23:
            print(f"EOD verification waiting: {completed_count}/{len(legs)} matches finished.")
            return

        all_won = won_count == len(legs)
        final_status = "won" if all_won else "settled"
        total_odds = float(existing_slip.get("total_odds") or 1.0)
        b_maker = existing_slip.get("bookmaker") or BOOKMAKER_NAME

        write_smart_combo_slip_json(
            today_iso,
            legs,
            total_odds,
            status=final_status,
            won_count=won_count,
            bookmaker=b_maker,
        )

        recap_caption = format_verified_slip_post(
            today_iso,
            legs,
            total_odds,
            won_count,
            bookmaker=b_maker,
        )
        banner = get_fallback_banner("betting", "GLOBAL", f"recap-{today_iso}")
        tg_ok, tg_msg_id = send_telegram_raw(recap_caption, banner, parse_mode="HTML")
        fb_ok, li_ok, x_ok = broadcast_to_social_targets(recap_caption, banner)

        pinned = False
        if tg_ok and all_won:
            pinned = pin_telegram_message(tg_msg_id)

        if tg_ok or fb_ok or li_ok or x_ok:
            try:
                requests.patch(
                    sb_rest_url(f"betting_slips?slip_date=eq.{today_iso}"),
                    headers={**HEADERS_SB, "Prefer": "return=minimal"},
                    json={
                        "legs": legs,
                        "status": final_status,
                        "verified_at": datetime.now(timezone.utc).isoformat(),
                    },
                    timeout=12,
                )
            except Exception as e:
                print(f"betting_slips EOD patch warning: {e}")
            print(
                f"Posted EOD verified slip recap ({won_count}/{len(legs)} won, "
                f"pinned={pinned}, tg={tg_ok}, fb={fb_ok}, li={li_ok}, x={x_ok})."
            )


def extract_og_from_article(article_url: str) -> tuple[str, str]:
    if not article_url.startswith(("https://", "http://")):
        return "", ""
    try:
        resp = requests.get(article_url, headers=HEADERS_HTTP, timeout=10, allow_redirects=True)
        if not resp.ok or not resp.text:
            return "", ""
        page = resp.text[:140000]

        og_vid = re.search(
            r'<meta[^>]+(?:property|name)=["\']og:video(?::secure_url)?["\'][^>]+content=["\'](https?://[^"\']+)["\']',
            page,
            re.I,
        )
        if og_vid:
            v_url = html.unescape(og_vid.group(1).strip())
            if v_url.startswith("http://"):
                v_url = "https://" + v_url[7:]
            if is_usable_media_url(v_url) and re.search(r"\.(mp4|webm)(\?|$)", v_url, re.I):
                return v_url, "video"

        for pattern in (
            r'<meta[^>]+(?:property|name)=["\']og:image(?::secure_url)?["\'][^>]+content=["\'](https?://[^"\']+)["\']',
            r'<meta[^>]+content=["\'](https?://[^"\']+)["\'][^>]+(?:property|name)=["\']og:image(?::secure_url)?["\']',
            r'<meta[^>]+(?:property|name)=["\']twitter:image(?::src)?["\'][^>]+content=["\'](https?://[^"\']+)["\']',
        ):
            og_img = re.search(pattern, page, re.I)
            if og_img:
                img_url = html.unescape(og_img.group(1).strip())
                if img_url.startswith("http://"):
                    img_url = "https://" + img_url[7:]
                if is_usable_media_url(img_url):
                    return img_url, "image"
    except Exception as e:
        print(f"OG fetch skipped for {article_url}: {e}")
    return "", ""


def extract_media_from_entry(entry, article_url: str, lane: str, region: str, title: str = "") -> tuple[str, str]:
    for enc in entry.get("enclosures", []):
        href = html.unescape((enc.get("href") or enc.get("url") or "").strip())
        mime = (enc.get("type") or "").lower()
        if is_usable_media_url(href):
            if "video" in mime or re.search(r"\.(mp4|webm|mov)(\?|$)", href, re.I):
                return href, "video"
            if "image" in mime or re.search(r"\.(jpg|jpeg|png|webp)(\?|$)", href, re.I):
                return href, "image"

    for key in ("media_content", "media_thumbnail"):
        for item in entry.get(key, []):
            href = html.unescape((item.get("url") or "").strip())
            if is_usable_media_url(href):
                if re.search(r"\.(mp4|webm)(\?|$)", href, re.I):
                    return href, "video"
                return href, "image"

    raw_html = entry.get("summary", "") or ""
    if entry.get("content"):
        raw_html += " " + " ".join(c.get("value", "") for c in entry["content"])
    vid_match = re.search(r'src=["\'](https?://[^"\']+\.(?:mp4|webm))["\']', raw_html, re.I)
    if vid_match and is_usable_media_url(vid_match.group(1)):
        return html.unescape(vid_match.group(1)), "video"

    for img_match in re.finditer(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', raw_html, re.I):
        candidate = html.unescape(img_match.group(1).strip())
        if is_usable_media_url(candidate):
            return candidate, "image"

    og_url, og_type = extract_og_from_article(article_url)
    if og_url:
        return og_url, og_type

    return get_fallback_banner(lane, region, seed_text=title or article_url), "image"


def fetch_rss_entries(feed_url: str, source_name: str) -> list:
    try:
        resp = requests.get(feed_url, headers=HEADERS_HTTP, timeout=12, allow_redirects=True)
        if resp.ok and resp.content:
            parsed = feedparser.parse(resp.content)
            if parsed.entries:
                return parsed.entries
    except Exception as e:
        print(f"HTTP RSS fetch fallback ({source_name}): {e}")

    try:
        parsed = feedparser.parse(feed_url)
        return parsed.entries or []
    except Exception as e:
        print(f"Feed parse error ({source_name}): {e}")
        return []


def ingest_feeds(max_per_feed: int = 2):
    inserted = 0
    for feed_cfg in FEEDS:
        region = feed_cfg.get("region", "GLOBAL")
        entries = fetch_rss_entries(feed_cfg["url"], feed_cfg["source"])

        for entry in entries[:max_per_feed]:
            title = clean_text(entry.get("title", ""), max_len=160)
            link = (entry.get("link") or "").strip()
            if not title or not link.startswith(("https://", "http://")):
                continue

            raw_summary = entry.get("summary") or entry.get("description") or title
            summary = clean_text(raw_summary, max_len=340)
            if len(summary) < 10:
                summary = f"{title} — Read full update and join the live discussion."

            lane = detect_lane(title, summary, feed_cfg["lane"])
            raw_media_url, media_type = extract_media_from_entry(entry, link, lane, region, title=title)
            media_url = pick_best_image_url(raw_media_url, media_type, lane, region, seed_text=title)

            payload = {
                "title": title,
                "summary": summary,
                "feed_lane": lane,
                "region": region,
                "source_name": feed_cfg["source"],
                "source_url": link,
                "media_url": media_url,
                "media_type": media_type,
                "author_name": feed_cfg["source"],
                "is_user_post": False,
                "status": "published",
            }

            target_url = sb_rest_url("feed_posts?on_conflict=source_url")
            res = requests.post(
                target_url,
                headers={**HEADERS_SB, "Prefer": "resolution=ignore-duplicates,return=minimal"},
                json=payload,
                timeout=15,
            )
            if res.status_code in (200, 201, 204):
                inserted += 1
            elif res.status_code == 400 and "on_conflict" in (res.text or "").lower():
                res_plain = requests.post(
                    sb_rest_url("feed_posts"),
                    headers={**HEADERS_SB, "Prefer": "resolution=ignore-duplicates,return=minimal"},
                    json=payload,
                    timeout=15,
                )
                if res_plain.status_code in (200, 201, 204):
                    inserted += 1
                else:
                    print(f"Insert warning ({res_plain.status_code}) [{target_url}]: {res_plain.text[:220]}")
            else:
                print(f"Insert warning ({res.status_code}) [{target_url}]: {res.text[:220]}")

    print(f"Ingest pass complete (processed up to {inserted} items).")


def build_social_caption(post: dict) -> str:
    lane_tags = {
        "breaking": "🚨 BREAKING NEWS",
        "trending": "🔥 TRENDING NOW",
        "football": "⚽ FOOTBALL NEWS",
        "community": "💬 COMMUNITY POST",
    }
    badge = lane_tags.get(post.get("feed_lane"), "🔥 TRENDING NOW")
    region_label = REGION_LABELS.get(post.get("region") or "GLOBAL", "🌍 Global")
    title = clean_text(post.get("title", ""), max_len=150)
    summary = clean_text(post.get("summary", ""), max_len=240)
    source = clean_text(post.get("source_name", "DTP Global"), max_len=40)
    share_post_url = get_post_share_url(post)

    return (
        f"{badge} • {region_label} | {source}\n\n"
        f"{title}\n\n"
        f"{summary}\n\n"
        f"💬 Read & Comment: {share_post_url}"
    )


def send_telegram_post(post: dict) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID:
        print("[TG] Credentials not configured; skipping.")
        return False

    caption = build_social_caption(post)
    media_url = (post.get("media_url") or "").strip()
    media_type = post.get("media_type") or "image"
    lane = post.get("feed_lane") or "trending"
    region = post.get("region") or "GLOBAL"
    fallback_url = get_fallback_banner(lane, region, seed_text=post.get("title") or "")
    base_tg = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

    try:
        if media_url.startswith("https://") and media_type == "video":
            r = requests.post(
                f"{base_tg}/sendVideo",
                data={"chat_id": TELEGRAM_CHANNEL_ID, "video": media_url, "caption": caption[:1020]},
                timeout=20,
            )
            if r.ok:
                return True
            print(f"[TG] sendVideo failed ({r.status_code}): {r.text[:220]}")

        for candidate_url in (media_url, fallback_url):
            if candidate_url.startswith(("https://", "http://")) and len(caption) <= 1020:
                sent_photo, _ = _send_tg_photo_with_upload(base_tg, caption, candidate_url)
                if sent_photo:
                    return True

        r = requests.post(
            f"{base_tg}/sendMessage",
            data={
                "chat_id": TELEGRAM_CHANNEL_ID,
                "text": caption,
                "disable_web_page_preview": False,
            },
            timeout=15,
        )
        if r.ok:
            return True
        print(f"[TG] sendMessage failed ({r.status_code}): {r.text[:200]}")
        return False
    except Exception as e:
        print(f"[TG] Send error: {e}")
        return False


def send_social_webhook(post: dict):
    if not SOCIAL_WEBHOOK_URL.startswith("https://"):
        return
    try:
        share_url = get_post_share_url(post)
        requests.post(
            SOCIAL_WEBHOOK_URL,
            json={
                "id": post.get("id"),
                "lane": post.get("feed_lane"),
                "region": post.get("region", "GLOBAL"),
                "title": post.get("title"),
                "summary": post.get("summary"),
                "media_url": post.get("media_url"),
                "media_type": post.get("media_type"),
                "caption": build_social_caption(post),
                "site_url": share_url,
                "live_url": get_post_live_url(post),
                "hub_url": SITE_URL,
            },
            timeout=12,
        )
    except Exception as e:
        print(f"Social webhook warning: {e}")


def broadcast_unposted(batch_limit: int = 4):
    query = sb_rest_url(
        f"feed_posts?status=eq.published&broadcasted_at=is.null"
        f"&order=created_at.desc&limit={batch_limit}"
    )
    res = requests.get(query, headers=HEADERS_SB, timeout=15)
    if not res.ok:
        print(f"Could not fetch unbroadcasted posts: {res.status_code} [{query}] {res.text[:220]}")
        return

    posts = res.json() or []
    if not posts:
        print("No new posts waiting to broadcast.")
        return

    now_iso = datetime.now(timezone.utc).isoformat()
    for post in reversed(posts):
        post_id = post["id"]
        share_url = export_static_post_page(post)
        caption = build_social_caption(post)
        best_img = pick_best_image_url(
            post.get("media_url") or "",
            post.get("media_type") or "image",
            post.get("feed_lane") or "trending",
            post.get("region") or "GLOBAL",
            seed_text=post.get("title") or "",
        )

        tg_ok = send_telegram_post(post)
        fb_ok, li_ok, x_ok = broadcast_to_social_targets(caption, best_img, share_url)
        send_social_webhook(post)

        if tg_ok or fb_ok or li_ok or x_ok:
            patch_res = requests.patch(
                sb_rest_url(f"feed_posts?id=eq.{urllib.parse.quote(str(post_id))}"),
                headers={**HEADERS_SB, "Prefer": "return=minimal"},
                json={"broadcasted_at": now_iso},
                timeout=15,
            )
            print(
                f"Broadcasted post {post_id} "
                f"(tg={tg_ok}, fb={fb_ok}, li={li_ok}, x={x_ok}, patch={patch_res.status_code})"
            )
        else:
            print(f"Skipped marking post {post_id} as broadcasted because no social destination succeeded.")


def export_ai_discovery_files(limit: int = 30):
    query = sb_rest_url(
        f"feed_posts?status=eq.published&order=is_pinned.desc,created_at.desc&limit={limit}"
    )
    res = requests.get(query, headers=HEADERS_SB, timeout=15)
    raw_posts = res.json() if res.ok else []

    seen_guids = set()
    posts = []
    for p in (raw_posts or []):
        guid_key = str(p.get("id") or p.get("source_url") or p.get("title") or "").strip()
        if not guid_key or guid_key in seen_guids:
            continue
        seen_guids.add(guid_key)
        posts.append(p)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    exported_count = 0
    for p in posts:
        if p.get("id"):
            export_static_post_page(p)
            exported_count += 1

    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}</loc>
    <lastmod>{now_iso}</lastmod>
    <changefreq>hourly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>{JOBS_URL}</loc>
    <lastmod>{now_iso}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
</urlset>
"""
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    rss_items = []
    for p in posts:
        title = html.escape(clean_text(p.get("title", ""), max_len=160))
        summary = html.escape(clean_text(p.get("summary", ""), max_len=320))
        region = html.escape(p.get("region") or "GLOBAL")
        lane = html.escape(p.get("feed_lane") or "trending")
        guid = html.escape(str(p.get("id") or p.get("source_url") or title))
        post_link = html.escape(get_post_share_url(p))
        media_url = (p.get("media_url") or "").strip()
        enclosure = (
            f'<enclosure url="{html.escape(media_url)}" type="image/jpeg" />'
            if media_url.startswith("https://")
            else ""
        )
        rss_items.append(
            f"""    <item>
      <title>[{region}] {title}</title>
      <link>{post_link}</link>
      <guid isPermaLink="false">{guid}</guid>
      <category>{lane}</category>
      <description>{summary}</description>
      {enclosure}
    </item>"""
        )

    feed_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
  <channel>
    <title>DTP Global — Breaking News, Trending &amp; Football</title>
    <link>{SITE_URL}</link>
    <description>Real-time global and regional breaking news, football updates, remote job listings, and creator tools.</description>
{chr(10).join(rss_items)}
  </channel>
</rss>
"""
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write(feed_xml)

    lines = [
        "# DTP Global",
        "",
        "> Real-time global and regional breaking news, trending stories, football updates, remote job listings, and creator monetization tools.",
        "",
        "## Core Pages",
        f"- [DTP Global Live Timeline]({SITE_URL}): Real-time breaking news, trending updates, and football feed across Nigeria (NG), UK, US, Europe (EU), Russia (RU), Iran (IR), Israel (IL), Australia (AU), and Global.",
        f"- [Remote Jobs, Marketplace & Sponsorships]({JOBS_URL}): Curated remote work opportunities, digital offers, and sponsorship placements.",
        "",
        "## Latest Headlines",
    ]
    for p in posts[:20]:
        t = clean_text(p.get("title", ""), max_len=140)
        s = clean_text(p.get("summary", ""), max_len=200)
        r = p.get("region") or "GLOBAL"
        p_url = get_post_share_url(p)
        lines.append(f"- [{r}] **{t}** — {s} ({p_url})")

    with open("llms.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Exported sitemap.xml, feed.xml, llms.txt ({len(posts)} items) and {exported_count} post pages.")


if __name__ == "__main__":
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("Warning: Missing SUPABASE_URL or SUPABASE_KEY environment variables.")
    else:
        print(f"Using Supabase endpoint: {SUPABASE_URL}")
    send_dtp_indicator_push_alerts()
    temu_payload = sync_temu_marketplace()
    broadcast_temu_deal_to_telegram(temu_payload)
    process_daily_betting_slips()
    ingest_feeds(max_per_feed=2)
    broadcast_unposted(batch_limit=4)
    export_ai_discovery_files(limit=30)
