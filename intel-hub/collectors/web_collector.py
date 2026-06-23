"""外部情报平台 — HTML 网页采集器"""

from datetime import datetime
from typing import List

from bs4 import BeautifulSoup

from .base import BaseCollector


class WebCollector(BaseCollector):
    """
    通用网页采集器。
    子类覆写 `parse_items(soup)` 适配不同网站的 HTML 结构。
    """

    # 子类覆写这些选择器
    ITEM_SELECTOR = "article"
    TITLE_SELECTOR = "h2 a, h3 a"
    LINK_SELECTOR = "a"

    async def fetch(self) -> List[dict]:
        resp = await self._get(self.url)
        soup = BeautifulSoup(resp.text, "lxml")
        return self.parse_items(soup)

    def parse_items(self, soup: BeautifulSoup) -> List[dict]:
        articles = []
        items = soup.select(self.ITEM_SELECTOR)

        for item in items:
            title_el = item.select_one(self.TITLE_SELECTOR)
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")
            if link and not link.startswith("http"):
                # 相对路径补全
                from urllib.parse import urljoin
                link = urljoin(self.url, link)

            if title and link:
                articles.append(self.normalize({
                    "title": title,
                    "url": link,
                    "raw_html": str(item)[:2000],
                    "published_at": datetime.now(),
                }))

        return articles
