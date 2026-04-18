import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

import yaml

from src.models import VideoInfo

RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def fetch_recent_videos(channel_id: str, channel_name: str, max_retries: int = 5) -> list[VideoInfo]:
    """Fetch recent videos from a YouTube channel via RSS feed."""
    url = RSS_URL.format(channel_id=channel_id)

    for attempt in range(max_retries):
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            "Accept": "application/atom+xml, application/xml, text/xml, */*",
        })
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            break
        except (urllib.error.HTTPError, urllib.error.URLError) as e:
            if attempt < max_retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise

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


def fetch_all_channels(config_path: str = "config.yaml") -> list[VideoInfo]:
    """Fetch recent videos from all configured channels."""
    config = load_config(config_path)
    all_videos = []
    for channel in config.get("channels", []):
        try:
            videos = fetch_recent_videos(channel["channel_id"], channel["name"])
            all_videos.extend(videos)
        except Exception as e:
            print(f"[WARN] {channel['name']} RSS 피드 실패: {e}", file=sys.stderr)
    return all_videos


if __name__ == "__main__":
    videos = fetch_all_channels()
    result = [
        {"video_id": v.video_id, "title": v.title, "channel": v.channel_name, "published": v.published, "url": v.url}
        for v in videos
    ]
    print(json.dumps(result, ensure_ascii=False, indent=2))
