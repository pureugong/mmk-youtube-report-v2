import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import yaml

from src.models import VideoInfo

RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
CHANNEL_VIDEOS_URL = "https://www.youtube.com/channel/{channel_id}/videos"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _parse_relative_korean_time(text: str) -> str:
    """Convert a Korean relative time string (e.g. '12시간 전', '1일 전') to ISO date."""
    if not text:
        return ""
    now = datetime.now(timezone.utc)
    m = re.search(r"(\d+)\s*(분|시간|일|주|개월|년)\s*전", text)
    if not m:
        return ""
    n = int(m.group(1))
    unit = m.group(2)
    delta = {
        "분": timedelta(minutes=n),
        "시간": timedelta(hours=n),
        "일": timedelta(days=n),
        "주": timedelta(weeks=n),
        "개월": timedelta(days=n * 30),
        "년": timedelta(days=n * 365),
    }.get(unit, timedelta(0))
    return (now - delta).isoformat()


def _fetch_via_rss(channel_id: str, channel_name: str) -> list[VideoInfo]:
    url = RSS_URL.format(channel_id=channel_id)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    videos = []
    for entry in root.findall("atom:entry", NAMESPACES):
        video_id_el = entry.find("yt:videoId", NAMESPACES)
        title_el = entry.find("atom:title", NAMESPACES)
        published_el = entry.find("atom:published", NAMESPACES)

        if video_id_el is None or video_id_el.text is None:
            continue

        video_id = video_id_el.text
        title = title_el.text if title_el is not None and title_el.text else ""
        published = published_el.text if published_el is not None and published_el.text else ""

        videos.append(
            VideoInfo(
                video_id=video_id,
                title=title,
                channel_name=channel_name,
                content_label="",
                published=published,
                url=f"https://www.youtube.com/watch?v={video_id}",
            )
        )
    return videos


def _fetch_via_html(channel_id: str, channel_name: str) -> list[VideoInfo]:
    """Fallback: scrape the channel /videos page and parse ytInitialData."""
    url = CHANNEL_VIDEOS_URL.format(channel_id=channel_id)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": BROWSER_UA, "Accept-Language": "ko,en;q=0.9"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        html_data = resp.read().decode("utf-8", errors="replace")

    m = re.search(r"var ytInitialData = (\{.+?\});</script>", html_data)
    if not m:
        return []

    data = json.loads(m.group(1))
    videos: list[VideoInfo] = []
    try:
        tabs = data["contents"]["twoColumnBrowseResultsRenderer"]["tabs"]
    except (KeyError, TypeError):
        return []

    grid_items = []
    for tab in tabs:
        tr = tab.get("tabRenderer") or {}
        content = tr.get("content") or {}
        grid = content.get("richGridRenderer")
        if grid and grid.get("contents"):
            grid_items = grid["contents"]
            break

    for item in grid_items:
        vr = (
            item.get("richItemRenderer", {})
            .get("content", {})
            .get("videoRenderer")
        )
        if not vr:
            continue
        vid = vr.get("videoId")
        if not vid:
            continue
        title_runs = vr.get("title", {}).get("runs", [])
        title = "".join(r.get("text", "") for r in title_runs)
        if not title:
            title = vr.get("title", {}).get("simpleText", "")
        pub_text = vr.get("publishedTimeText", {}).get("simpleText", "")
        published = _parse_relative_korean_time(pub_text)
        videos.append(
            VideoInfo(
                video_id=vid,
                title=title,
                channel_name=channel_name,
                content_label="",
                published=published,
                url=f"https://www.youtube.com/watch?v={vid}",
            )
        )
    return videos


def fetch_recent_videos(channel_id: str, channel_name: str) -> list[VideoInfo]:
    """Fetch recent videos from a YouTube channel.

    Tries the Atom RSS feed first; falls back to scraping the channel /videos
    page when the RSS endpoint is unavailable (YouTube sometimes returns 404/5xx).
    """
    try:
        return _fetch_via_rss(channel_id, channel_name)
    except Exception as e:
        print(
            f"[warn] RSS fetch failed for {channel_name} ({channel_id}): {e}; "
            f"falling back to HTML scrape",
            file=sys.stderr,
        )
        return _fetch_via_html(channel_id, channel_name)


def fetch_all_channels(config_path: str = "config.yaml") -> list[VideoInfo]:
    """Fetch recent videos from all configured channels."""
    config = load_config(config_path)
    all_videos = []
    for channel in config.get("channels", []):
        videos = fetch_recent_videos(channel["channel_id"], channel["name"])
        all_videos.extend(videos)
    return all_videos


if __name__ == "__main__":
    videos = fetch_all_channels()
    result = [
        {"video_id": v.video_id, "title": v.title, "channel": v.channel_name, "published": v.published, "url": v.url}
        for v in videos
    ]
    print(json.dumps(result, ensure_ascii=False, indent=2))
