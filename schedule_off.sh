#!/bin/bash
# 自動取得を止める
LABEL="local.it-news-calendar.fetch"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null && echo "✓ 自動取得を止めました" || echo "自動取得は設定されていません"
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
