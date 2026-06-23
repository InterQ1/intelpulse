"""外部情报平台 — RSS 采集器"""

from datetime import datetime
from typing import List

import feedparser
import httpx

from .base import BaseCollector


class RSSCollector(BaseCollector):
    """通用 RSS 采集器，支持 RSS 2.0 / Atom"""

    async def fetch(self) -> List[dict]:
        """走 httpx 拉取 RSS XML（兼容内网 SSL），feedparser 解析"""
        # httpx 统一拉取，确保 SSL_VERIFY 配置生效
        resp = await self._get(self.url)
        xml_text = resp.text

        import asyncio
        loop = asyncio.get_running_loop()
        feed = await loop.run_in_executor(None, feedparser.parse, xml_text)

        if feed.bozo and not feed.entries:
            raise ValueError(f"RSS 解析失败 [{self.name}]: {feed.bozo_exception}")

        return self._parse_feed(feed)

    def _parse_feed(self, feed) -> List[dict]:
        articles = []
        for entry in feed.entries:
            published = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6])

            article = {
                "title": entry.get("title", "").strip(),
                "url": entry.get("link", ""),
                "raw_html": entry.get("summary", ""),
                "published_at": published or datetime.now(),
            }

            if article["title"] and article["url"]:
                articles.append(self.normalize(article))

        return articles
