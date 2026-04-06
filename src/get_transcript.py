import json
import os
import re
import subprocess
import sys
import tempfile


def parse_vtt(vtt_text: str) -> str:
    """Parse VTT subtitle text and return clean transcript."""
    lines = vtt_text.split("\n")
    texts = []
    seen = set()

    for line in lines:
        line = line.strip()
        if not line or line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}", line):
            continue
        if "align:" in line or "position:" in line:
            continue
        clean = re.sub(r"<[^>]+>", "", line).strip()
        if clean and clean not in seen:
            seen.add(clean)
            texts.append(clean)

    return " ".join(texts)


def get_transcript(video_id: str) -> str | None:
    """Fetch Korean transcript for a YouTube video using yt-dlp.

    Returns the full transcript text or None if unavailable.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "sub")
        cmd = [
            "yt-dlp",
            "--no-check-certificates",
            "--js-runtimes", "node",
            "--remote-components", "ejs:github",
            "--write-sub",
            "--write-auto-sub",
            "--sub-lang", "ko",
            "--skip-download",
            "--sub-format", "vtt",
            "-o", output_path,
            f"https://www.youtube.com/watch?v={video_id}",
        ]

        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            print(f"[WARN] Timeout fetching transcript for {video_id}", file=sys.stderr)
            return None

        vtt_file = os.path.join(tmpdir, "sub.ko.vtt")
        if not os.path.exists(vtt_file):
            print(f"[WARN] No Korean subtitle found for {video_id}", file=sys.stderr)
            return None

        with open(vtt_file, "r", encoding="utf-8") as f:
            vtt_text = f.read()

        return parse_vtt(vtt_text)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m src.get_transcript <video_id> [--full]")
        sys.exit(1)
    video_id = sys.argv[1]
    full_mode = "--full" in sys.argv
    text = get_transcript(video_id)
    if text:
        if full_mode:
            print(text)
        else:
            print(json.dumps({"video_id": video_id, "transcript_length": len(text), "preview": text[:500]}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"video_id": video_id, "transcript": None}, ensure_ascii=False))
