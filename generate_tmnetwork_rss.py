#!/usr/bin/env python3
"""TMNETWORK Official (fanksintelligence.com) のニュースページから
RSS 2.0 フィードを生成するスクリプト。

公式サイトには RSS が無いため、サイトマップ
(https://fanksintelligence.com/sitemap.xml) から記事 URL と lastmod を集め、
タイトルと公開日時は各記事ページに埋め込まれた状態データ
(window.__pinia の title / _meta.publishedAt) から取得する。

前回生成したフィード (出力先ファイル) があれば、既知の記事については
タイトルと公開日時を再利用し、詳細ページの取得は新規記事だけに絞る。

使い方:
    python3 generate_tmnetwork_rss.py [--limit 60] [--output tmnetwork_news.xml] [--feed-url URL]

標準ライブラリのみで動作する (Python 3.9+)。ネットワークへのアクセス先は
fanksintelligence.com のみ。
"""

import argparse
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

BASE = "https://fanksintelligence.com"
NEWS_URL = BASE + "/news"
SITEMAP_URL = BASE + "/sitemap.xml"
USER_AGENT = (
    "Mozilla/5.0 (compatible; tmnetwork-rss-generator/1.0; personal RSS generator)"
)
SM_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ARTICLE_RE = re.compile(r"^https://fanksintelligence\.com/news/[A-Za-z0-9_\-]+$")


def fetch(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept-Language": "ja"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def collect_article_urls() -> list:
    """サイトマップ (index → 子サイトマップ) から記事 URL と lastmod を集める。"""
    entries = {}

    def read_sitemap(url: str):
        root = ET.fromstring(fetch(url))
        if root.tag.endswith("sitemapindex"):
            for loc in root.findall(".//sm:loc", SM_NS):
                if loc.text:
                    read_sitemap(loc.text.strip())
        else:
            for u in root.findall("sm:url", SM_NS):
                loc = u.findtext("sm:loc", default="", namespaces=SM_NS).strip()
                lastmod = u.findtext("sm:lastmod", default="", namespaces=SM_NS).strip()
                if ARTICLE_RE.match(loc):
                    entries[loc] = lastmod

    read_sitemap(SITEMAP_URL)
    items = [
        {"url": url, "lastmod": lastmod} for url, lastmod in entries.items()
    ]
    items.sort(key=lambda x: x["lastmod"], reverse=True)
    return items


def load_cache(path: str) -> dict:
    """前回生成したフィードから guid → (title, pubDate文字列) を読み込む。"""
    cache = {}
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return cache
    for item in root.findall(".//item"):
        guid = (item.findtext("guid") or "").strip()
        title = (item.findtext("title") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if guid and title:
            cache[guid] = (title, pub)
    return cache


def parse_detail(html: str):
    """記事ページの window.__pinia から title と publishedAt (epoch ms) を取る。"""
    i = html.find("window.__pinia")
    seg = html[i:] if i >= 0 else html
    title = None
    m = re.search(r'\.title="((?:[^"\\]|\\.)*)"', seg)
    if m:
        try:
            title = json.loads('"' + m.group(1) + '"')
        except ValueError:
            title = m.group(1)
    published_ms = None
    m = re.search(r"publishedAt:new Date\((\d+)\)", seg)
    if m:
        published_ms = int(m.group(1))
    return title, published_ms


def rfc822_from_ms(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return format_datetime(dt, usegmt=True)


def rfc822_from_iso(iso: str) -> str:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return format_datetime(dt.astimezone(timezone.utc), usegmt=True)


def build_rss(items: list, feed_url: str = "") -> str:
    now = format_datetime(datetime.now(timezone.utc), usegmt=True)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        "<channel>",
        "<title>TMNETWORK Official - NEWS &amp; TOPICS</title>",
        f"<link>{NEWS_URL}</link>",
        "<description>TMNETWORKの最新情報・お知らせ"
        "（TMNETWORK Official ニュースの非公式 RSS フィード）</description>",
        "<language>ja</language>",
        f"<lastBuildDate>{now}</lastBuildDate>",
    ]
    if feed_url:
        lines.append(
            f'<atom:link href="{escape(feed_url)}" rel="self" '
            'type="application/rss+xml"/>'
        )
    for it in items:
        lines.append("<item>")
        lines.append(f"<title>{escape(it['title'])}</title>")
        lines.append(f"<link>{escape(it['url'])}</link>")
        lines.append(f'<guid isPermaLink="true">{escape(it["url"])}</guid>')
        if it.get("pubDate"):
            lines.append(f"<pubDate>{it['pubDate']}</pubDate>")
        lines.append("</item>")
    lines.append("</channel>")
    lines.append("</rss>")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="fanksintelligence.com ニュースの RSS を生成")
    ap.add_argument("--limit", type=int, default=60,
                    help="フィードに含める最新記事数 (既定: 60)")
    ap.add_argument("--output", default="tmnetwork_news.xml",
                    help="出力先ファイル (既定: tmnetwork_news.xml)")
    ap.add_argument("--feed-url", default="",
                    help="公開先のフィード URL (atom:link self に記載)")
    args = ap.parse_args()

    articles = collect_article_urls()[: max(1, args.limit)]
    if not articles:
        print("記事が取得できませんでした", file=sys.stderr)
        return 1

    cache = load_cache(args.output)
    items = []
    fetched = 0
    for art in articles:
        url = art["url"]
        if url in cache:
            title, pub = cache[url]
            items.append({"url": url, "title": title, "pubDate": pub})
            continue
        try:
            title, published_ms = parse_detail(fetch(url))
        except Exception as e:  # 1件の失敗で全体を止めない
            print(f"詳細取得に失敗: {url}: {e}", file=sys.stderr)
            title, published_ms = None, None
        fetched += 1
        if fetched:
            time.sleep(0.5)
        if not title:
            print(f"タイトルが取れなかったため除外: {url}", file=sys.stderr)
            continue
        pub = ""
        if published_ms:
            pub = rfc822_from_ms(published_ms)
        elif art["lastmod"]:
            try:
                pub = rfc822_from_iso(art["lastmod"])
            except ValueError:
                pub = ""
        items.append({"url": url, "title": title, "pubDate": pub})

    if not items:
        print("フィードに含める記事がありませんでした", file=sys.stderr)
        return 1
    xml = build_rss(items, feed_url=args.feed_url)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"{len(items)} 件の記事で {args.output} を生成しました"
          f"（詳細ページ取得: {fetched} 件）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
