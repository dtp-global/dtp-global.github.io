import glob
import os
import re
import sys
import time
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

NON_US_RE = re.compile(
    r"\b(osun|lagos|abuja|nigeria|nigerian|adeleke|kano|rivers|oyo|enugu|tinubu|buhari|naira|efcc|cbn)\b",
    re.I,
)
DEFAULT_US_HEADLINE = "US Breaking Briefing - Live Coverage"


def require_env(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val


def refresh_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(
            f"OAuth token refresh failed ({resp.status_code}): {resp.text}. "
            "If this is invalid_grant, re-run get_token.py (Testing mode tokens expire every ~7 days) "
            "and update YOUTUBE_REFRESH_TOKEN."
        )
    data = resp.json()
    token = data.get("access_token")
    if not token:
        raise RuntimeError(f"Token response missing access_token: {data}")
    return token


def load_headline() -> str:
    path = os.environ.get("SHORT_HEADLINE_FILE", "data/headline.txt").strip()
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            text = re.sub(r"\s+", " ", f.read()).strip()
            if text and not NON_US_RE.search(text):
                trimmed = text[:90].rstrip(" ,;:-")
                return trimmed or DEFAULT_US_HEADLINE
    return DEFAULT_US_HEADLINE


def find_video_file() -> str:
    candidates = sorted(
        glob.glob("data/*.mp4") + glob.glob("posts/*.mp4") + glob.glob("*.mp4")
    )
    if not candidates:
        raise FileNotFoundError(
            "No .mp4 video found in data/, posts/, or repo root."
        )
    return candidates[0]


def main() -> int:
    client_id = require_env("YOUTUBE_CLIENT_ID")
    client_secret = require_env("YOUTUBE_CLIENT_SECRET")
    refresh_token = require_env("YOUTUBE_REFRESH_TOKEN")

    raw_privacy = os.environ.get("YOUTUBE_PRIVACY_STATUS", "private").strip().lower()
    if raw_privacy not in {"private", "unlisted", "public"}:
        print(
            f"WARNING: Invalid YOUTUBE_PRIVACY_STATUS='{raw_privacy}', defaulting to 'private'.",
            file=sys.stderr,
        )
        privacy_status = "private"
    else:
        privacy_status = raw_privacy

    access_token = refresh_access_token(client_id, client_secret, refresh_token)
    video_path = find_video_file()
    headline = load_headline()

    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )

    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    title = f"{headline} #Shorts"[:100]
    description = (
        f"{headline}\n\n"
        "Automated US-first news briefing from DTP Global News "
        "(https://dtp-global.github.io/).\n\n"
        "#Shorts #USNews #BreakingNews #DTPGlobalNews"
    )

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": [
                "DTP Global News",
                "US News",
                "Shorts",
                "Breaking News",
                "Live Briefing",
            ],
            "categoryId": "25",  # News & Politics
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    retries = 0
    while response is None:
        try:
            _, response = request.next_chunk()
        except HttpError as exc:
            status = exc.resp.status if exc.resp is not None else 0
            if status in {500, 502, 503, 504} and retries < 5:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise
        except requests.RequestException:
            if retries < 5:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise

    video_id = response.get("id")
    print(f"VIDEO: {video_path}")
    print(f"TITLE: {title}")
    print(f"PRIVACY: {privacy_status}")
    print(f"UPLOAD SUCCESS: https://www.youtube.com/shorts/{video_id} (id={video_id})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
