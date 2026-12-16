#!/usr/bin/env python3
"""ITニュースのRSS/Atomを取得して data/articles.json と data.js に保存する。

保存するのは タイトル・URL・日付・配信元 だけ（記事本文は保存しない）。
同じフィードへのアクセスは MIN_INTERVAL_MIN 分に1回までに制限している。
使い方:  python3 fetch.py          （通常）
        python3 fetch.py --force  （間隔制限を無視して取得）
"""
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
ARTICLES = DATA_DIR / "articles.json"
STATE = DATA_DIR / "state.json"
DATA_JS = BASE / "data.js"
MIN_INTERVAL_MIN = 60          # 同じフィードは60分以上あけて取得
WAIT_BETWEEN_FEEDS = 2         # フィード間で2秒待つ
JST = timezone(timedelta(hours=9))
UA = "it-news-calendar/0.1 (personal RSS reader)"
# タイトルにこの言葉が入る記事は「ニュースではない」として除外する（自由に追加OK）
EXCLUDE_WORDS = ["[PR]", "【PR】", "PR:", "（PR）", "Sponsored", "セール", "クーポン", "プレゼント", "キャンペーン", "連載", "まとめ"]

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "rss1": "http://purl.org/rss/1.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def parse_date(text):
    if not text:
        return None
    text = text.strip()
    try:
        d = parsedate_to_datetime(text)          # RSS 2.0 (RFC 822)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))  # Atom / dc:date
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=JST)
    return d.astimezone(JST)


def txt(el, path):
    found = el.find(path, NS)
    return found.text.strip() if found is not None and found.text else ""


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    if root.tag == "{%s}feed" % NS["atom"]:                       # Atom
        for e in root.findall("atom:entry", NS):
            link = ""
            for l in e.findall("atom:link", NS):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
                    break
            date = txt(e, "atom:published") or txt(e, "atom:updated")
            items.append((txt(e, "atom:title"), link, date))
    elif root.tag == "rss":                                        # RSS 2.0
        for i in root.iter("item"):
            date = txt(i, "pubDate") or txt(i, "dc:date")
            items.append((txt(i, "title"), txt(i, "link"), date))
    else:                                                          # RSS 1.0 (RDF)
        for i in root.findall("rss1:item", NS):
            items.append((txt(i, "rss1:title"), txt(i, "rss1:link"), txt(i, "dc:date")))
    return items


def is_excluded(title):
    return any(w in title for w in EXCLUDE_WORDS)


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def main():
    force = "--force" in sys.argv
    feeds = load(BASE / "feeds.json", [])
    DATA_DIR.mkdir(exist_ok=True)
    names = {f["name"] for f in feeds}
    # feeds.json から外した配信元の記事と、除外ワード入りの記事は消す
    articles = {a["url"]: a for a in load(ARTICLES, [])
                if a["source"] in names and not is_excluded(a["title"])}
    state = load(STATE, {})
    now = datetime.now(JST)

    for i, feed in enumerate(feeds):
        last = state.get(feed["url"])
        if not force and last and time.time() - last < MIN_INTERVAL_MIN * 60:
            print(f"- {feed['name']}: 前回から{MIN_INTERVAL_MIN}分たっていないのでスキップ")
            continue
        if i:
            time.sleep(WAIT_BETWEEN_FEEDS)
        try:
            req = urllib.request.Request(feed["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                entries = parse_feed(r.read())
        except Exception as e:  # 1つ失敗しても他は続ける
            print(f"! {feed['name']}: 取得失敗 ({e})")
            continue
        state[feed["url"]] = time.time()
        added = 0
        for title, url, date in entries:
            if not url or url in articles or is_excluded(title):
                continue
            d = parse_date(date) or now
            articles[url] = {
                "title": title,
                "url": url,
                "date": d.isoformat(timespec="minutes"),
                "source": feed["name"],
            }
            added += 1
        print(f"✓ {feed['name']}: {len(entries)}件中 {added}件を新規追加")

    rows = sorted(articles.values(), key=lambda a: a["date"], reverse=True)
    ARTICLES.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    STATE.write_text(json.dumps(state), encoding="utf-8")
    colors = {f["name"]: f.get("color", "#868e96") for f in feeds}
    DATA_JS.write_text(
        "window.ARTICLES = " + json.dumps(rows, ensure_ascii=False) + ";\n"
        "window.SOURCE_COLORS = " + json.dumps(colors, ensure_ascii=False) + ";\n"
        f"window.UPDATED_AT = {json.dumps(now.isoformat(timespec='minutes'))};\n",
        encoding="utf-8",
    )
    print(f"合計 {len(rows)}件 → index.html をブラウザで開いてください")


if __name__ == "__main__":
    main()
