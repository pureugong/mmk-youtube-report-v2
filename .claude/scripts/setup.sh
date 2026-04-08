#!/bin/bash
# Auto-install CLI tools in remote Claude Code environments

# Only run in remote environments
if [ "$CLAUDE_CODE_REMOTE" != "true" ]; then
  exit 0
fi

# Install mmk CLI for YouTube transcript extraction
if ! command -v mmk &>/dev/null; then
  npm install -g @magic-meal-kits/cli 2>/dev/null
fi

exit 0
