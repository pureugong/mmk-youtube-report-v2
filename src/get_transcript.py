import json
import subprocess
import sys


def get_transcript(video_id: str) -> str | None:
    """Fetch Korean transcript for a YouTube video using mmk CLI.

    Requires MMK_SERVER and MMK_TOKEN environment variables.
    Returns the full transcript text or None if unavailable.
    """
    cmd = ["mmk", "youtube", "transcript", video_id, "--format", "text"]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        print(f"[WARN] Timeout fetching transcript for {video_id}", file=sys.stderr)
        return None
    except FileNotFoundError:
        print("[ERROR] mmk CLI not found. Install with: npm install -g @magic-meal-kits/cli", file=sys.stderr)
        return None

    if result.returncode != 0:
        print(f"[WARN] No Korean subtitle found for {video_id}", file=sys.stderr)
        return None

    text = result.stdout.strip()
    if not text:
        print(f"[WARN] No Korean subtitle found for {video_id}", file=sys.stderr)
        return None

    return text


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
