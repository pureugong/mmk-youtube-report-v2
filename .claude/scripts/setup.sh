#!/bin/bash
# Auto-install CLI tools in remote Claude Code environments

# Only run in remote environments
if [ "$CLAUDE_CODE_REMOTE" != "true" ]; then
  exit 0
fi

# Install yt-dlp for YouTube transcript downloads
if ! command -v yt-dlp &>/dev/null; then
  pip install yt-dlp --break-system-packages --quiet 2>/dev/null
fi

exit 0
