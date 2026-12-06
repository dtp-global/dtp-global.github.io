import csv
import io
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

OUT_PATH = os.path.join("data", "fuel_power_rates.json")
WAT = timezone(timedelta(hours=1))


def fetch_text(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "DTP-Global-EnergyBot/1.0 (+https://dtp-global.github.io)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def load_existing():
    if os.path.exists(OUT_PATH):
        try:
            with open(OUT_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"regions": {}}


def fetch_uk_gov_fuel():
    """Fetch official UK DESNZ weekly road fuel CSV."""
    try:
        page = fetch_text("https://www.gov.uk/government/statistics/weekly-road-fuel-prices")
        match = re.search(r'https://assets\.publishing\.service\.gov\.uk/[^"\']+\.csv', page)
        if not match:
            return None
        csv_text = fetch_text(match.group(0))
        rows = list(csv.reader(io.StringIO(csv_text)))
        for row in reversed(rows):
            nums = []
            for cell in row:
                cleaned = cell.strip().replace(",", "")
                if re.match(r"^\d{3}(\.\d+)?$", cleaned):
                    val = float(cleaned)
                    if 120.0 <= val <= 230.0:
                        nums.append(val)
            if len(nums) >= 2:
                return round(nums[0], 1), round(nums[1], 1)
    except Exception as e:
        print("UK fuel sync note:", e)
    return None


def fetch_ng_pump_check(current_petrol=1350, current_diesel=1650):
    """Scan verified Nigerian business RSS feeds for official petrol/diesel pump updates."""
    feeds = [
        "https://nairametrics.com/feed/",
        "https://businessday.ng/feed/"
    ]
    detected_petrol = None
    detected_diesel = None

    for feed_url in feeds:
        try:
            xml_data = fetch_text(feed_url, timeout=12)
            root = ET.fromstring(xml_data)
            for item in root.findall(".//item")[:25]:
                title = (item.findtext("title") or "").lower()
                desc = (item.findtext("description") or "").lower()
                blob = f"{title} {desc}"

                if any(k in blob for k in ("petrol", "pms", "fuel price", "nnpc", "dangote")):
                    m = re.search(r"(?:₦|ngn|n)\s*(1,[0-5]\d{2}|[89]\d{2})", blob)
                    if m:
                        val = int(m.group(1).replace(",", ""))
                        if 950 <= val <= 1650:
                            detected_petrol = val

                if any(k in blob for k in ("diesel", "ago")):
                    m = re.search(r"(?:₦|ngn|n)\s*(1,[3-9]\d{2}|2,[0-5]\d{2})", blob)
                    if m:
                        val = int(m.group(1).replace(",", ""))
                        if 1350 <= val <= 2300:
                            detected_diesel = val
        except Exception as e:
            print("NG feed check note:", e)

    return detected_petrol or current_petrol, detected_diesel or current_diesel


def main():
    existing = load_existing()
    regions = existing.get("regions", {})

    ng_prev = regions.get("NG", {})
    ng_petrol, ng_diesel = fetch_ng_pump_check(
        ng_prev.get("petrolDefault", 1350),
        ng_prev.get("dieselDefault", 1650)
    )
    nnpc_ref = max(950, int(round((ng_petrol - 160) / 10.0) * 10))
    indep_ref = ng_petrol + 30

    regions["NG"] = {
        "petrolDefault": ng_petrol,
        "dieselDefault": ng_diesel,
        "presets": [
            {"label": f"NNPC ~₦{nnpc_ref:,}", "grade": "petrol", "price": nnpc_ref},
            {"label": f"Lagos Pump ₦{ng_petrol:,}", "grade": "petrol", "price": ng_petrol},
            {"label": f"Independent ₦{indep_ref:,}", "grade": "petrol", "price": indep_ref},
            {"label": f"Diesel AGO ₦{ng_diesel:,}", "grade": "diesel", "price": ng_diesel}
        ],
        "tiers": ng_prev.get("tiers", [
            {"label": "Band A (₦209.5/kWh)", "rate": 209.5},
            {"label": "Band B (₦68.0/kWh)", "rate": 68.0},
            {"label": "Band C (₦56.0/kWh)", "rate": 56.0},
            {"label": "Band D/E (₦42.0/kWh)", "rate": 42.0}
        ])
    }

    uk_prev = regions.get("UK", {})
    uk_live = fetch_uk_gov_fuel()
    uk_petrol = uk_live[0] if uk_live else uk_prev.get("petrolDefault", 149.5)
    uk_diesel = uk_live[1] if uk_live else uk_prev.get("dieselDefault", 178.0)
    uk_supermarket = round(uk_petrol - 4.5, 1)

    regions["UK"] = {
        "petrolDefault": uk_petrol,
        "dieselDefault": uk_diesel,
        "presets": [
            {"label": f"Supermarket {uk_supermarket}p", "grade": "petrol", "price": uk_supermarket},
            {"label": f"UK Avg Petrol {uk_petrol}p", "grade": "petrol", "price": uk_petrol},
            {"label": f"UK Diesel {uk_diesel}p", "grade": "diesel", "price": uk_diesel}
        ],
        "tiers": uk_prev.get("tiers", [
            {"label": "Standard Cap (24.5p/kWh)", "rate": 0.245},
            {"label": "Off-Peak Night (8.5p/kWh)", "rate": 0.085},
            {"label": "Peak Evening (34.0p/kWh)", "rate": 0.34}
        ])
    }

    payload = {
        "updated_at": datetime.now(WAT).strftime("%Y-%m-%d %H:%M WAT"),
        "source": "DTP Automated Daily Energy & Pump Sync",
        "regions": regions
    }

    os.makedirs("data", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print("Updated", OUT_PATH, "at", payload["updated_at"])


if __name__ == "__main__":
    main()
