#!/usr/bin/env bash
# 一键运行：解密微信朋友圈 DB 并生成可视化报告
# 用法: ./run.sh <sns.db路径> <keys.log路径> [salt]
set -e

DB_PATH="${1:-$HOME/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/*/db_storage/sns/sns.db}"
KEYS_LOG="${2:-/tmp/wechat_frida_keys.log}"
SALT="${3:-}"

DECRYPTED="/tmp/sns_decrypted_$(date +%s).db"
JSON_OUT="/tmp/moments_$(date +%s).json"
HTML_OUT="/tmp/moments_report_$(date +%s).html"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== Step 1: Decrypting DB =="
if [ -n "$SALT" ]; then
  python3 "$SCRIPT_DIR/scripts/decrypt_helper.py" --log "$KEYS_LOG" --target sns --db-path "$DB_PATH" --output "$DECRYPTED" --salt "$SALT"
else
  python3 "$SCRIPT_DIR/scripts/decrypt_helper.py" --log "$KEYS_LOG" --target sns --db-path "$DB_PATH" --output "$DECRYPTED"
fi

echo ""
echo "== Step 2: Parsing moments data =="
python3 "$SCRIPT_DIR/scripts/parse_moments.py" --input "$DECRYPTED" --output "$JSON_OUT"

echo ""
echo "== Step 3: Generating HTML report =="
python3 "$SCRIPT_DIR/scripts/generate_moments_report.py" --input "$JSON_OUT" --output "$HTML_OUT"

echo ""
echo "== Done =="
echo "  Decrypted DB: $DECRYPTED"
echo "  JSON:         $JSON_OUT"
echo "  HTML Report:  $HTML_OUT"
echo ""
echo "Open the HTML in your browser:"
echo "  open '$HTML_OUT'"
