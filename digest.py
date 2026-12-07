import os
import requests
from datetime import datetime, timezone

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)
BREVO_API_KEY = os.environ["BREVO_API_KEY"]
SENDER_EMAIL = os.environ["SENDER_EMAIL"]

SB_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

def get_top_posts(limit=5):
    url = f"{SUPABASE_URL}/rest/v1/feed_posts?status=eq.published&order=created_at.desc&limit={limit}"
    res = requests.get(url, headers=SB_HEADERS, timeout=20)
    res.raise_for_status()
    return res.json()

def get_subscribers():
    url = f"{SUPABASE_URL}/rest/v1/subscribers?status=eq.active&select=email,region"
    res = requests.get(url, headers=SB_HEADERS, timeout=20)
    res.raise_for_status()
    return res.json()

def build_html(posts):
    items_html = ""
    for p in posts:
        title = p.get("title", "Breaking Update")
        summary = (p.get("summary") or p.get("content") or "")[:160]
        link = p.get("url") or "https://dtp-global.github.io/"
        category = (p.get("category") or "News").upper()
        items_html += f"""
        <div style="padding:14px 0;border-bottom:1px solid #e5e7eb;">
          <span style="font-size:11px;font-weight:700;color:#2563eb;">{category}</span>
          <h3 style="margin:4px 0 6px;font-size:16px;">
            <a href="{link}" style="color:#111827;text-decoration:none;">{title}</a>
          </h3>
          <p style="margin:0 0 8px;font-size:14px;color:#4b5563;line-height:1.45;">{summary}...</p>
          <a href="{link}" style="font-size:13px;font-weight:600;color:#2563eb;text-decoration:none;">Read full story →</a>
        </div>
        """

    today = datetime.now(timezone.utc).strftime("%B %d, %Y")
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#ffffff;padding:24px;border:1px solid #e5e7eb;border-radius:12px;">
      <h2 style="margin:0 0 4px;color:#0f172a;">DTP Global Daily Briefing</h2>
      <p style="margin:0 0 18px;font-size:13px;color:#64748b;">{today} • Breaking News, Live Traffic, Fuel & Football</p>
      {items_html}
      <div style="margin-top:22px;padding:16px;background:#f8fafc;border-radius:10px;text-align:center;">
        <p style="margin:0 0 10px;font-size:14px;color:#334155;">Enjoying free daily news & live tools?</p>
        <a href="https://selar.com/showlove/dtpglobal" style="display:inline-block;padding:10px 18px;background:#e11d48;color:#ffffff;font-weight:700;border-radius:8px;text-decoration:none;margin-right:8px;">❤️ Support DTP Global</a>
        <a href="https://dtp-global.github.io/" style="display:inline-block;padding:10px 18px;background:#0f172a;color:#ffffff;font-weight:700;border-radius:8px;text-decoration:none;">Open Live Feed</a>
      </div>
    </div>
    """

def send_digest():
    posts = get_top_posts(5)
    subscribers = get_subscribers()
    if not posts or not subscribers:
        print(f"Skipping send: posts={len(posts)}, subscribers={len(subscribers)}")
        return

    html_body = build_html(posts)
    subject = f"DTP Global Brief: {posts[0].get('title', 'Top Stories Today')[:55]}"

    for sub in subscribers:
        payload = {
            "sender": {"name": "DTP Global", "email": SENDER_EMAIL},
            "to": [{"email": sub["email"]}],
            "subject": subject,
            "htmlContent": html_body,
        }
        r = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": BREVO_API_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json=payload,
            timeout=20,
        )
        print(f"Sent to {sub['email']}: {r.status_code}")

if __name__ == "__main__":
    send_digest()
