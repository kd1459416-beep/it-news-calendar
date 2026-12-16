#!/bin/bash
# fetch.py を3時間ごとに自動実行する設定（macOS の launchd を使用）
# 使い方:  bash schedule_on.sh        止めるとき: bash schedule_off.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="$(command -v python3)"
LABEL="local.it-news-calendar.fetch"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
INTERVAL=10800   # 秒（10800 = 3時間）

mkdir -p "$DIR/data" "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>$PY</string><string>$DIR/fetch.py</string></array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>StartInterval</key><integer>$INTERVAL</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/data/fetch.log</string>
  <key>StandardErrorPath</key><string>$DIR/data/fetch.log</string>
  <key>EnvironmentVariables</key><dict><key>PYTHONIOENCODING</key><string>utf-8</string></dict>
</dict>
</plist>
PLIST

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "✓ 自動取得を設定しました（3時間ごと／Macがスリープ中だった分は起きたときに実行）"
echo "  Python: $PY"
echo "  ログ:   $DIR/data/fetch.log"
echo "初回の取得を待っています…"
sleep 25
tail -n 10 "$DIR/data/fetch.log" 2>/dev/null || echo "(まだログがありません。少し待ってから: tail $DIR/data/fetch.log)"
if grep -q "Operation not permitted" "$DIR/data/fetch.log" 2>/dev/null; then
  echo
  echo "⚠ macOSが「書類」フォルダへの自動アクセスを止めています。"
  echo "  システム設定 → プライバシーとセキュリティ → フルディスクアクセス で上の Python を許可してから、もう一度 bash schedule_on.sh を実行してください。"
fi
