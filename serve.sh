#!/bin/bash
# 家のWi-Fiにつながったスマホからカレンダーを見るための簡易サーバー
# 使い方: bash serve.sh   （止めるときは control + C）
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=8000
IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)"
echo "スマホ（同じWi-Fi）のブラウザで次のURLを開いてください:"
echo "  http://$IP:$PORT/"
echo "止めるときは control + C"
cd "$DIR" && python3 -m http.server "$PORT" --bind 0.0.0.0
