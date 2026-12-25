import glob
import json
import os
import re

NON_US_RE = re.compile(
    r"\b(osun|lagos|abuja|nigeria|adeleke|kano|rivers|oyo|enugu)\b",
    re.I,
)
US_RE = re.compile(
    r"\b(u\.s\.|us|united states|washington|white house|congress|senate|fed|wall street|nyse|new york|california|texas|florida)\b",
    re.I,
)
DEFAULT_HEADLINE = "US Breaking Briefing - Live Coverage"


def main() -> None:
    os.makedirs("data", exist_ok=True)
    files = sorted(glob.glob("data/*.json"))
    us_files = [p for p in files if re.search(r"(us|usa|america|breaking)", p, re.I)]
    ordered_files = us_files + [p for p in files if p not in us_files]

    best_headline = None
    fallback_headline = DEFAULT_HEADLINE

    for path in ordered_files:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            items = (
                data
                if isinstance(data, list)
                else (data.get("items") or data.get("articles") or data.get("news") or [])
            )
            for item in items:
                if not isinstance(item, dict):
                    continue
                title = (item.get("title") or item.get("headline") or "").strip()
                if not title:
                    continue
                region = str(
                    item.get("country") or item.get("region") or item.get("source") or ""
                )
                clean = re.sub(r"\s+", " ", title.replace(":", " -"))[:100]
                if NON_US_RE.search(clean) or NON_US_RE.search(region):
                    continue
                if (
                    path in us_files
                    or US_RE.search(clean)
                    or re.search(r"\b(us|usa)\b", region, re.I)
                ):
                    best_headline = clean
                    break
                if fallback_headline == DEFAULT_HEADLINE:
                    fallback_headline = clean
            if best_headline:
                break
        except Exception:
            continue

    headline = best_headline or fallback_headline
    with open("data/headline.txt", "w", encoding="utf-8") as f:
        f.write(headline)
    print("HEADLINE:", headline)


if __name__ == "__main__":
    main()
