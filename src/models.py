from dataclasses import dataclass


@dataclass
class VideoInfo:
    video_id: str
    title: str
    channel_name: str
    content_label: str
    published: str
    url: str
    transcript: str | None = None
    paid: bool = False
