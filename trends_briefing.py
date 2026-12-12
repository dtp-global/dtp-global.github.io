import os
import html
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

REGIONS = {
    "US": "United States",
    "NG": "Nigeria",
    "GB": "United Kingdom",
}

def fetch_trends(geo="US", limit=8):
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    ns = {"ht": "https://trends.google.com/trending/rss"}
    items = []

    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        traffic_el = item.find("ht:approx_traffic", ns)
        traffic = traffic_el.text.strip() if traffic_el is not None and traffic_el.text else "Trending"

        news_items = []
        for ni in item.findall("ht:news_item", ns)[:2]:
            ntitle = html.unescape((ni.findtext("ht:news_item_title", default="", namespaces=ns) or "").strip())
            nurl = (ni.findtext("ht:news_item_url", default="", namespaces=ns) or "").strip()
            nsrc = (ni.findtext("ht:news_item_source", default="", namespaces=ns) or "").strip()
            if ntitle and nurl:
                news_items.append((ntitle, nurl, nsrc))

        if title:
            items.append({
                "topic": title,
                "traffic": traffic,
                "news": news_items,
            })
    return items

def build_html_page(date_str, updated_str, all_trends):
    nav_pills = []
    sections = []
    for geo, label in REGIONS.items():
        rows = all_trends.get(geo, [])
        if not rows:
            continue
        sec_id = f"region-{geo.lower()}"
        nav_pills.append(f'<a class="jump-pill" href="#{sec_id}">{html.escape(label)}</a>')
        cards = []
        for idx, t in enumerate(rows, 1):
            links_html = "".join(
                f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(nt)}</a> <small>({html.escape(s)})</small></li>'
                for nt, u, s in t["news"]
            )
            topic_js = html.escape(t["topic"], quote=True)
            traffic_js = html.escape(t["traffic"], quote=True)
            cards.append(f"""
            <article class="trend-card">
              <div class="card-head">
                <h3><span class="rank">#{idx}</span> <span class="topic-title">{html.escape(t['topic'])}</span></h3>
                <span class="badge">{html.escape(t['traffic'])}</span>
              </div>
              <ul>{links_html}</ul>
              <div class="card-actions">
                <button class="share-btn" type="button" onclick="shareTrend('{topic_js}', '{traffic_js}')">↗ Share</button>
              </div>
            </article>""")
        sections.append(f'<section id="{sec_id}"><h2>{html.escape(label)} Top Search Trends</h2>{"".join(cards)}</section>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Daily Google Trends Briefing ({date_str}) | DTP Global</title>
  <meta name="description" content="Top surging Google search trends across the US, Nigeria, and UK for {date_str} with live news context.">
  <link rel="stylesheet" href="/style.css">
  <style>
    html {{ scroll-behavior: smooth; }}
    .date-nowrap {{ white-space: nowrap; }}
    .updated-note {{ font-size: 0.82rem; color: #8b949e; margin-top: 6px; }}
    .jump-bar {{
      position: sticky; top: 0; z-index: 20;
      display: flex; gap: 8px; flex-wrap: nowrap; overflow-x: auto;
      padding: 10px 0; margin: 14px 0 20px;
      background: rgba(13, 17, 23, 0.94); backdrop-filter: blur(8px);
      border-bottom: 1px solid #262f3a;
    }}
    .jump-pill {{
      flex: 0 0 auto; padding: 6px 12px; border-radius: 999px;
      background: #151b23; border: 1px solid #262f3a; color: #f3f6fa;
      font-size: 0.82rem; font-weight: 700; text-decoration: none;
    }}
    .jump-pill:hover {{ border-color: #58a6ff; }}
    section {{ scroll-margin-top: 62px; }}
    .trend-card {{
      background: #151b23; border: 1px solid #262f3a; border-radius: 12px;
      padding: 14px; margin-bottom: 12px;
    }}
    .card-head {{
      display: flex; align-items: flex-start; justify-content: space-between;
      gap: 10px; margin-bottom: 8px;
    }}
    .trend-card h3 {{ margin: 0; font-size: 1rem; line-height: 1.35; }}
    .topic-title {{ text-transform: capitalize; }}
    .badge {{
      flex: 0 0 auto; display: inline-block; padding: 2px 9px; border-radius: 999px;
      font-size: 0.75rem; font-weight: 800; background: rgba(240,136,62,0.16);
      color: #ffa657; border: 1px solid rgba(240,136,62,0.4);
    }}
    .trend-card ul {{ padding-left: 18px; margin: 0 0 10px; }}
    .trend-card li {{ margin-bottom: 5px; line-height: 1.45; }}
    .card-actions {{ display: flex; justify-content: flex-end; }}
    .share-btn {{
      background: transparent; color: #58a6ff; border: 1px solid #262f3a;
      border-radius: 999px; padding: 4px 10px; font-size: 0.78rem; font-weight: 600;
      cursor: pointer;
    }}
    .share-btn:hover {{ border-color: #58a6ff; }}
    .cta-box {{
      margin: 28px 0 16px; padding: 18px; border-radius: 12px;
      background: #151b23; border: 1px solid #262f3a; text-align: center;
    }}
    .cta-box h3 {{ margin: 0 0 6px; font-size: 1.05rem; }}
    .cta-box p {{ margin: 0 0 12px; font-size: 0.9rem; color: #8b949e; }}
    .cta-btn {{
      display: inline-block; padding: 9px 16px; border-radius: 999px;
      background: #2f81f7; color: #fff; font-weight: 700; text-decoration: none;
      font-size: 0.9rem;
    }}
  </style>
</head>
<body>
  <main style="max-width:760px;margin:1.5rem auto;padding:0 1rem;">
    <p><a href="/">← Back to DTP Global Live Feed</a></p>
    <h1>Daily Google Trends Briefing — <span class="date-nowrap">{date_str}</span></h1>
    <p>Automated search intelligence tracking the fastest-rising queries across the US, Nigeria, and the UK.</p>
    <p class="updated-note">Updated daily · {updated_str}</p>
    <nav class="jump-bar" aria-label="Jump to region">
      {''.join(nav_pills)}
      <a class="jump-pill" href="#top">↑ Top</a>
    </nav>
    {''.join(sections)}
    <aside class="cta-box">
      <h3>Want live breaking updates?</h3>
      <p>Return to the DTP Global Live Feed for real-time news, football scores, and daily brief alerts.</p>
      <a class="cta-btn" href="/">Open DTP Global Live Feed</a>
    </aside>
  </main>
  <script>
    function shareTrend(topic, traffic) {{
      const url = window.location.href;
      const text = 'Trending on DTP Global: ' + topic + ' (' + traffic + ' searches)';
      if (navigator.share) {{
        navigator.share({{ title: 'DTP Global Trends', text: text, url: url }}).catch(() => {{}});
      }} else if (navigator.clipboard) {{
        navigator.clipboard.writeText(text + ' ' + url).then(() => alert('Link copied!'));
      }}
    }}
  </script>
</body>
</html>"""

def main():
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    updated_str = now.strftime("%b %d, %Y · %H:%M UTC")
    os.makedirs("posts", exist_ok=True)

    all_trends = {}
    for geo in REGIONS:
        try:
            all_trends[geo] = fetch_trends(geo=geo, limit=8)
        except Exception as e:
            print(f"Warning fetching {geo}: {e}")
            all_trends[geo] = []

    page_html = build_html_page(date_str, updated_str, all_trends)

    slug = f"posts/google-trends-briefing-{date_str}.html"
    with open(slug, "w", encoding="utf-8") as f:
        f.write(page_html)

    latest_path = "posts/latest-trends.html"
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(page_html)

    print(f"Wrote {slug} and {latest_path}")

if __name__ == "__main__":
    main()
