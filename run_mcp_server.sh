#!/bin/bash
# Launch script for via54ADIdeahub MCP Server
# This script activates the virtual environment and starts the MCP server via stdio
# Used for TRAE MCP integration — configure in TRAE Settings > MCP > Add Server

set -euo pipefail

# Resolve the project directory from this script's own location, so the launcher
# works on macOS, Linux, WSL and Git Bash without hardcoded absolute paths.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Python interpreter resolution order:
#   1. VIA54_ADIDEHUB_PYTHON override
#   2. local .mcp_venv (POSIX layout)
#   3. local .mcp_venv (Windows layout)
#   4. python3 on PATH
#   5. python on PATH
if [ -n "${VIA54_ADIDEHUB_PYTHON:-}" ]; then
    PYTHON="$VIA54_ADIDEHUB_PYTHON"
elif [ -x "$SCRIPT_DIR/.mcp_venv/bin/python" ]; then
    PYTHON="$SCRIPT_DIR/.mcp_venv/bin/python"
elif [ -x "$SCRIPT_DIR/.mcp_venv/Scripts/python.exe" ]; then
    PYTHON="$SCRIPT_DIR/.mcp_venv/Scripts/python.exe"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    PYTHON="$(command -v python)"
else
    echo "via54ADIdeahub: no Python interpreter found. Create .mcp_venv or set VIA54_ADIDEHUB_PYTHON." >&2
    exit 1
fi

exec "$PYTHON" "$SCRIPT_DIR/mcp_server.py"
