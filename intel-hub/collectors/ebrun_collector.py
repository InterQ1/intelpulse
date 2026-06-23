"""外部情报平台 — 亿邦动力采集器"""

import re
from datetime import datetime
from typing import List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import BaseCollector


class EbrunCollector(BaseCollector):
    """亿邦动力 (ebrun.com) 专用采集器，按日期 URL 模式匹配新闻链接"""

    async def fetch(self) -> List[dict]:
        import httpx
        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            resp = await client.get(self.url, headers={
                "User-Agent": self._random_ua(),
                "Accept": "text/html,application/xhtml+xml",
            })
            resp.raise_for_status()

        return self._parse(resp.text)

    def _parse(self, html: str) -> List[dict]:
        soup = BeautifulSoup(html, "lxml")
        articles = []
        seen = set()

        for a in soup.select("a[href]"):
            href = a.get("href", "")
            # 匹配新闻链接: /YYYYMMDD/xxxxx.shtml
            m = re.search(r"/(\d{8})/(\d+)\.shtml", href)
            if not m:
                continue

            title = a.get_text(strip=True)
            if len(title) < 10:
                continue

            full_url = urljoin("https://www.ebrun.com", href)
            if full_url in seen:
                continue
            seen.add(full_url)

            # 从 URL 提取发布日期
            try:
                published = datetime.strptime(m.group(1), "%Y%m%d")
            except ValueError:
                published = datetime.now()

            articles.append(self.normalize({
                "title": title,
                "url": full_url,
                "raw_html": "",
                "published_at": published,
            }))

        return articles
