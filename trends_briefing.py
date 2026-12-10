import os
import html
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

REGIONS = {
    "NG": "Nigeria",
    "US": "United States",
    "GB": "United Kingdom",
}

def fetch_trends(geo="NG", limit=8):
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

def build_html_page(date_str, all_trends):
    sections = []
    for geo, label in REGIONS.items():
        rows = all_trends.get(geo, [])
        if not rows:
            continue
        cards = []
        for idx, t in enumerate(rows, 1):
            links_html = "".join(
                f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(nt)}</a> <small>({html.escape(s)})</small></li>'
                for nt, u, s in t["news"]
            )
            cards.append(f"""
            <article class="trend-card">
              <h3>#{idx} {html.escape(t['topic'])} <span class="badge">{html.escape(t['traffic'])}</span></h3>
              <ul>{links_html}</ul>
            </article>""")
        sections.append(f"<section><h2>{html.escape(label)} Top Search Trends</h2>{''.join(cards)}</section>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Daily Google Trends Briefing ({date_str}) | DTP Global</title>
  <meta name="description" content="Top surging Google search trends across Nigeria, US, and UK for {date_str} with live news context.">
  <link rel="stylesheet" href="/style.css">
</head>
<body>
  <main style="max-width:860px;margin:2rem auto;padding:0 1rem;">
    <p><a href="/">← Back to DTP Global Live Feed</a></p>
    <h1>Daily Google Trends Briefing — {date_str}</h1>
    <p>Automated search intelligence tracking the fastest-rising queries across Nigeria, the US, and the UK.</p>
    {''.join(sections)}
  </main>
</body>
</html>"""

def main():
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    os.makedirs("posts", exist_ok=True)

    all_trends = {}
    for geo in REGIONS:
        try:
            all_trends[geo] = fetch_trends(geo=geo, limit=8)
        except Exception as e:
            print(f"Warning fetching {geo}: {e}")
            all_trends[geo] = []

    page_html = build_html_page(date_str, all_trends)

    slug = f"posts/google-trends-briefing-{date_str}.html"
    with open(slug, "w", encoding="utf-8") as f:
        f.write(page_html)

    latest_path = "posts/latest-trends.html"
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(page_html)

    print(f"Wrote {slug} and {latest_path}")

if __name__ == "__main__":
    main()
