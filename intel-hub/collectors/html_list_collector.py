"""外部情报平台 — 通用 HTML 列表页采集器（支持不同选择器和编码）"""

from datetime import datetime
from typing import List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import BaseCollector


class HtmlListCollector(BaseCollector):
    """
    通用 HTML 列表页采集器。
    不同网站的配置通过 name 匹配，在 SITE_CONFIG 中定义选择器。
    """

    # 站點配置：选择器 + 编码
    SITE_CONFIG = {
        "太平洋家居": {
            "selectors": ["li a[href*='news.pchouse.com']", "li a"],
            "encoding": "gbk",
            "title_min_len": 10,
        },
        "派代电商": {
            "selectors": ["h3 a"],
            "encoding": "utf-8",
            "title_min_len": 8,
        },
        "万维家电网": {
            "selectors": ["li a[href*='ea3w.com']", ".list a"],
            "encoding": "gbk",
            "title_min_len": 8,
        },
        "联商网": {
            "selectors": ["h3 a", "li a[href*='linkshop']", ".news-list a"],
            "encoding": "utf-8",
            "title_min_len": 8,
        },
    }

    async def fetch(self) -> List[dict]:
        config = self.SITE_CONFIG.get(self.name, {})
        selectors = config.get("selectors", ["h3 a", "li a", "a"])
        min_len = config.get("title_min_len", 8)

        import httpx
        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            resp = await client.get(self.url, headers={
                "User-Agent": self._random_ua(),
                "Accept": "text/html,application/xhtml+xml",
            })
            resp.raise_for_status()

        # 处理编码
        html = resp.text
        encoding = config.get("encoding", "")
        if encoding and encoding != "utf-8":
            try:
                html = resp.content.decode(encoding)
            except Exception:
                pass  # 保持原样

        soup = BeautifulSoup(html, "lxml")
        articles = []
        seen = set()

        for sel in selectors:
            items = soup.select(sel)
            if not items:
                continue

            for a in items:
                title = a.get_text(strip=True)
                if len(title) < min_len:
                    continue

                href = a.get("href", "")
                if not href or href.startswith("#") or href.startswith("javascript"):
                    continue

                full_url = urljoin(self.url, href)
                if full_url in seen:
                    continue
                seen.add(full_url)

                articles.append(self.normalize({
                    "title": title,
                    "url": full_url,
                    "raw_html": "",
                    "published_at": datetime.now(),
                }))

            if articles:
                break  # 第一个匹配到的选择器就够

        return articles
