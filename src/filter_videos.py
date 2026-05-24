import json
import sys

import yaml

from src.fetch_videos import fetch_all_channels, load_config
from src.models import VideoInfo


def filter_videos(videos: list[VideoInfo], config_path: str = "config.yaml") -> list[VideoInfo]:
    """Filter videos by content keywords defined in config."""
    config = load_config(config_path)

    channel_filters = {}
    channel_excludes = {}
    for channel in config.get("channels", []):
        channel_filters[channel["name"]] = channel.get("content_filters", [])
        channel_excludes[channel["name"]] = [kw.lower() for kw in channel.get("exclude_keywords", [])]

    matched = []
    for video in videos:
        title_lower = video.title.lower()
        excludes = channel_excludes.get(video.channel_name, [])
        if any(ex in title_lower for ex in excludes):
            continue
        filters = channel_filters.get(video.channel_name, [])
        for f in filters:
            if f["keyword"].lower() in title_lower:
                video.content_label = f["label"]
                video.paid = bool(f.get("paid", False))
                matched.append(video)
                break
    return matched


def fetch_and_filter(config_path: str = "config.yaml") -> list[VideoInfo]:
    """Fetch videos from all channels and filter by content keywords."""
    videos = fetch_all_channels(config_path)
    return filter_videos(videos, config_path)


if __name__ == "__main__":
    filtered = fetch_and_filter()
    result = [
        {
            "video_id": v.video_id,
            "title": v.title,
            "channel": v.channel_name,
            "label": v.content_label,
            "published": v.published,
            "url": v.url,
            "paid": v.paid,
        }
        for v in filtered
    ]
    print(json.dumps(result, ensure_ascii=False, indent=2))
