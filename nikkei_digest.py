#!/usr/bin/env python3
"""
日経新聞トピックス Discord ダイジェスト
- Googleニュース検索RSS (site:nikkei.com) を使って
  国際 / 国内 / 経済 の見出しを取得し、Discord Webhookへ送信する。
- 本文は取得せず、見出し・リンク・日時のみを扱う(著作権・有料壁対策)。
"""

import os
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import feedparser
import requests

JST = timezone(timedelta(hours=9))

# ------------------------------------------------------------------
# カテゴリ設定: 表示名 / 取得件数 / 検索キーワード(OR条件) / Discord埋め込み色
# ------------------------------------------------------------------
CATEGORIES = [
    {
        "label": "🌍 国際",
        "count": 3,
        "keywords": ["国際", "米国", "中国", "外交", "ウクライナ", "欧州", "中東"],
        "color": 0x3498DB,
    },
    {
        "label": "🇯🇵 国内",
        "count": 3,
        "keywords": ["政治", "国会", "内閣", "社会", "国内"],
        "color": 0xE74C3C,
    },
    {
        "label": "💹 経済",
        "count": 5,
        "keywords": ["経済", "日銀", "物価", "株価", "円相場", "金利", "景気", "GDP"],
        "color": 0x2ECC71,
    },
]

# 何時間以内の記事を対象にするか(Google Newsのwhen:指定に使う)
FRESHNESS_WINDOW = "1d"

DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")


def build_query(keywords: list[str]) -> str:
    or_clause = " OR ".join(keywords)
    return f"site:nikkei.com ({or_clause}) when:{FRESHNESS_WINDOW}"


def fetch_category_entries(keywords: list[str], limit: int, seen_links: set[str]):
    query = build_query(keywords)
    encoded = urllib.parse.quote_plus(query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=ja&gl=JP&ceid=JP:ja"

    feed = feedparser.parse(url)
    results = []
    for entry in feed.entries:
        link = entry.get("link", "")
        title = entry.get("title", "").strip()
        if not title or not link:
            continue
        # Googleニュースのtitleは "見出し - 日本経済新聞" のような形式なので整形
        if " - " in title:
            title = title.rsplit(" - ", 1)[0]

        dedupe_key = title  # タイトルで重複判定(同じ記事が複数カテゴリにヒットするため)
        if dedupe_key in seen_links:
            continue

        published = entry.get("published", "")
        results.append({"title": title, "link": link, "published": published})
        seen_links.add(dedupe_key)

        if len(results) >= limit:
            break

    return results


def build_discord_payload(all_results: dict) -> dict:
    today_jst = datetime.now(JST).strftime("%Y年%m月%d日")
    embeds = []

    for cat in CATEGORIES:
        entries = all_results.get(cat["label"], [])
        if not entries:
            description = "本日は該当ニュースが見つかりませんでした。"
        else:
            lines = []
            for e in entries:
                lines.append(f"[{e['title']}]({e['link']})")
            description = "\n\n".join(lines)

        embeds.append(
            {
                "title": cat["label"],
                "description": description,
                "color": cat["color"],
            }
        )

    payload = {
        "content": f"📅 **{today_jst}の日経ニュースダイジェスト**",
        "embeds": embeds,
    }
    return payload


def send_to_discord(payload: dict):
    if not DISCORD_WEBHOOK_URL:
        print("ERROR: 環境変数 DISCORD_WEBHOOK_URL が設定されていません。", file=sys.stderr)
        sys.exit(1)

    resp = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=15)
    if resp.status_code >= 300:
        print(f"ERROR: Discord送信失敗 status={resp.status_code} body={resp.text}", file=sys.stderr)
        sys.exit(1)
    print("Discordへの送信に成功しました。")


def main():
    seen_links: set[str] = set()
    all_results = {}

    for cat in CATEGORIES:
        entries = fetch_category_entries(cat["keywords"], cat["count"], seen_links)
        all_results[cat["label"]] = entries
        # Google Newsへの連続アクセスを避けるための小休止
        time.sleep(1)

    payload = build_discord_payload(all_results)
    send_to_discord(payload)


if __name__ == "__main__":
    main()
