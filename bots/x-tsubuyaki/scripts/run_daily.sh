#!/usr/bin/env bash
# 毎日の10案作成。Claude Code の設定は触らない。Xには投稿しない。
set -euo pipefail
cd "$(dirname "$0")"
exec python3 ./run_daily.py "$@"
