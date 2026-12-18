import os
from datetime import datetime, timezone
from urllib.parse import urlparse
import requests

raw_supabase_url = os.environ["SUPABASE_URL"].strip()
parsed_supabase = urlparse(
    raw_supabase_url if "://" in raw_supabase_url else f"https://{raw_supabase_url}"
)
SUPABASE_URL = f"https://{parsed_supabase.netloc}".rstrip("/")

SUPABASE_KEY = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or os.environ.get("SUPABASE_ANON_KEY")
    or ""
).strip()
BREVO_API_KEY = os.environ["BREVO_API_KEY"].strip()
BREVO_LIST_ID = int(os.environ.get("BREVO_LIST_ID", "2").strip() or "2")
SENDER_EMAIL = os.environ["SENDER_EMAIL"].strip()

if not SUPABASE_URL.startswith("https://") or ".supabase.co" not in SUPABASE_URL:
    raise ValueError(f"Invalid SUPABASE_URL format: {SUPABASE_URL!r}")

if not SUPABASE_KEY:
    raise ValueError("Missing Supabase API key in environment variables.")

SB_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

BREVO_HEADERS = {
    "api-key": BREVO_API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json",
}

REGION_NAME_TO_CODE = {
    "nigeria": "NG",
    "ng": "NG",
    "uk": "UK",
    "united kingdom": "UK",
    "us": "US",
    "usa": "US",
    "united states": "US",
    "europe": "EU",
    "eu": "EU",
    "russia": "RU",
    "ru": "RU",
    "iran": "IR",
    "ir": "IR",
    "israel": "IL",
    "il": "IL",
    "australia": "AU",
    "au": "AU",
    "global": "GLOBAL",
}


def sb_get(path_and_query):
    clean_path = path_and_query.lstrip("/")
    if clean_path.startswith("rest/v1/"):
        clean_path = clean_path[len("rest/v1/") :]
    url = f"{SUPABASE_URL}/rest/v1/{clean_path}"
    res = requests.get(url, headers=SB_HEADERS, timeout=20)
    if res.status_code == 404:
        raise RuntimeError(
            f"404 from Supabase at {url} — verify SUPABASE_URL is https://<project-ref>.supabase.co (no extra path) and feed_posts exists in public. Response: {res.text}"
        )
    if res.status_code == 401:
        raise RuntimeError(
            f"401 Unauthorized from Supabase at {url} — check SUPABASE_SERVICE_ROLE_KEY / SUPABASE_KEY in GitHub Secrets and workflow env. Response: {res.text}"
        )
    res.raise_for_status()
    return res.json()


def get_top_posts(limit=30):
    return sb_get(f"feed_posts?status=eq.published&order=created_at.desc&limit={limit}")


def normalize_region_code(raw_region):
    val = (raw_region or "").strip().lower()
    if not val or val == "all":
        return ""
    return REGION_NAME_TO_CODE.get(val, val.upper())


def select_posts_for_region(posts, raw_region, limit=5):
    code = normalize_region_code(raw_region)
    if not code:
        return posts[:limit]

    regional = [p for p in posts if (p.get("region") or "").strip().upper() == code]
    if len(regional) >= limit:
        return regional[:limit]

    seen_ids = {id(p) for p in regional}
    backfill = [p for p in posts if id(p) not in seen_ids]
    return (regional + backfill)[:limit]


def get_subscribers():
    subscribers = []
    seen = set()

    # 1. Fetch active (non-blacklisted) contacts from Brevo List #2
    url = f"https://api.brevo.com/v3/contacts/lists/{BREVO_LIST_ID}/contacts?limit=500"
    res = requests.get(url, headers=BREVO_HEADERS, timeout=20)
    res.raise_for_status()
    for contact in res.json().get("contacts", []):
        email = (contact.get("email") or "").strip().lower()
        attrs = contact.get("attributes") or {}
        region = attrs.get("REGION") or attrs.get("region") or ""
        if email and not contact.get("emailBlacklisted", False) and email not in seen:
            seen.add(email)
            subscribers.append({"email": email, "region": region})

    # 2. Also include any active rows in Supabase subscribers table (deduplicated)
    try:
        sb_rows = sb_get("subscribers?status=eq.active&select=email,region")
        for row in sb_rows:
            email = (row.get("email") or "").strip().lower()
            if email and email not in seen:
                seen.add(email)
                subscribers.append({"email": email, "region": row.get("region") or ""})
    except Exception as e:
        print(f"Supabase subscribers check skipped: {e}")

    return subscribers


def build_html(posts):
    items_html = ""
    for p in posts:
        title = p.get("title", "Breaking Update")
        raw_summary = (p.get("summary") or p.get("content") or "")[:160].strip().rstrip(".")
        link = p.get("source_url") or p.get("url") or "https://dtp-global.github.io/"
        tag = p.get("region") or p.get("category") or p.get("feed_lane") or "News"
        category = str(tag).upper()
        items_html += f"""
        <div style="padding:14px 0;border-bottom:1px solid #e5e7eb;">
          <span style="font-size:11px;font-weight:700;color:#2563eb;">{category}</span>
          <h3 style="margin:4px 0 6px;font-size:16px;">
            <a href="{link}" style="color:#111827;text-decoration:none;">{title}</a>
          </h3>
          <p style="margin:0 0 8px;font-size:14px;color:#4b5563;line-height:1.45;">{raw_summary}...</p>
          <a href="{link}" style="font-size:13px;font-weight:600;color:#2563eb;text-decoration:none;">Read full story →</a>
        </div>
        """

    today = datetime.now(timezone.utc).strftime("%B %d, %Y")
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#ffffff;padding:24px;border:1px solid #e5e7eb;border-radius:12px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="width:100%;margin-bottom:16px;border-bottom:1px solid #e5e7eb;padding-bottom:14px;">
        <tr>
          <td style="width:52px;vertical-align:middle;">
            <img src="https://dtp-global.github.io/logo.jpg" alt="DTP Global" width="44" height="44" style="border-radius:10px;display:block;object-fit:cover;" />
          </td>
          <td style="vertical-align:middle;padding-left:10px;">
            <h2 style="margin:0 0 2px;color:#0f172a;font-size:19px;line-height:1.2;">DTP Global Daily Briefing</h2>
            <p style="margin:0;font-size:12px;color:#64748b;">{today} • Breaking News, Live Traffic &amp; Football</p>
          </td>
        </tr>
      </table>
      {items_html}
      <div style="margin-top:22px;padding:16px;background:#f8fafc;border-radius:10px;text-align:center;">
        <p style="margin:0 0 10px;font-size:14px;color:#334155;">Enjoying free daily news &amp; live tools?</p>
        <a href="https://selar.com/showlove/dtpglobal" style="display:inline-block;padding:10px 18px;background:#e11d48;color:#ffffff;font-weight:700;border-radius:8px;text-decoration:none;margin:4px;">❤️ Support DTP Global</a>
        <a href="https://dtp-global.github.io/" style="display:inline-block;padding:10px 18px;background:#0f172a;color:#ffffff;font-weight:700;border-radius:8px;text-decoration:none;margin:4px;">Open Live Feed</a>
      </div>
    </div>
    """


def send_digest():
    posts = get_top_posts(30)
    subscribers = get_subscribers()
    if not posts or not subscribers:
        print(f"Skipping send: posts={len(posts)}, subscribers={len(subscribers)}")
        return

    for sub in subscribers:
        email = (sub.get("email") or "").strip()
        if not email:
            continue
        sub_posts = select_posts_for_region(posts, sub.get("region"), limit=5)
        html_body = build_html(sub_posts)
        subject = f"DTP Global Brief: {sub_posts[0].get('title', 'Top Stories Today')[:55]}"
        payload = {
            "sender": {"name": "DTP Global", "email": SENDER_EMAIL},
            "to": [{"email": email}],
            "subject": subject,
            "htmlContent": html_body,
        }
        r = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers=BREVO_HEADERS,
            json=payload,
            timeout=20,
        )
        print(f"Sent to {email}: {r.status_code} {r.text}")


if __name__ == "__main__":
    send_digest()
