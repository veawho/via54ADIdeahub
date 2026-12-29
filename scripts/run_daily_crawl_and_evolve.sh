#!/bin/bash
# run_daily_crawl_and_evolve.sh
# Scheduled execution wrapper for via54ADIdeahub daily case crawler and algorithm evolver.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# 仓库根目录：默认由脚本所在目录推导，可用 VIA54_ADIDEahub_DIR 覆盖
PROJECT_DIR="${VIA54_ADIDEahub_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
# 解释器：默认使用仓库内虚拟环境，可用 PYTHON_BIN 覆盖
PYTHON_BIN="${PYTHON_BIN:-$PROJECT_DIR/.mcp_venv/bin/python}"
SCRIPT="$PROJECT_DIR/scripts/daily_kb_crawler_and_evolver.py"
LOG_FILE="$PROJECT_DIR/logs/daily_crawl_and_evolve.log"
DATE_STR=$(date +"%Y-%m-%d %H:%M:%S")

# 可选的本地 bin 目录（mmx-cli 等），默认沿用调用方的 PATH，不再写死用户目录
if [ -n "${VIA54_LOCAL_BIN_DIR:-}" ]; then
    export PATH="$VIA54_LOCAL_BIN_DIR:$PATH"
fi
export MMX_CLI_PATH="${MMX_CLI_PATH:-$(command -v mmx-cli 2>/dev/null || command -v mmx 2>/dev/null || true)}"

mkdir -p "$PROJECT_DIR/logs"

echo "=================================================================" >> "$LOG_FILE"
echo "[$DATE_STR] Starting Daily Knowledge Base Crawl & Evolution Task" >> "$LOG_FILE"
echo "=================================================================" >> "$LOG_FILE"

if [ ! -x "$PYTHON_BIN" ]; then
    echo "[$DATE_STR] Python interpreter not found: $PYTHON_BIN" >> "$LOG_FILE"
    echo "[$DATE_STR] Set PYTHON_BIN or create .mcp_venv in $PROJECT_DIR." >> "$LOG_FILE"
    echo "Python interpreter not found: $PYTHON_BIN (set PYTHON_BIN or create .mcp_venv in $PROJECT_DIR)" >&2
    exit 1
fi
if [ ! -f "$SCRIPT" ]; then
    echo "[$DATE_STR] Script not found: $SCRIPT" >> "$LOG_FILE"
    echo "Script not found: $SCRIPT" >&2
    exit 1
fi

"$PYTHON_BIN" "$SCRIPT" --threshold 75.0 >> "$LOG_FILE" 2>&1
EXIT_CODE=$?

END_DATE=$(date +"%Y-%m-%d %H:%M:%S")
if [ $EXIT_CODE -eq 0 ]; then
    echo "[$END_DATE] Daily task finished successfully (code 0)." >> "$LOG_FILE"
else
    echo "[$END_DATE] Daily task failed with exit code $EXIT_CODE." >> "$LOG_FILE"
fi

exit $EXIT_CODE
