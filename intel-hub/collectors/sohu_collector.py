"""外部情报平台 — 搜狐搜索采集器"""

from datetime import datetime
from typing import List
from urllib.parse import urljoin, unquote

from bs4 import BeautifulSoup

from .base import BaseCollector


class SohuCollector(BaseCollector):
    """搜狐号搜索采集器"""

    SEARCH_URL = "https://search.sohu.com/"
    PAGE_SIZE = 15

    async def fetch(self) -> List[dict]:
        query = self._extract_query()

        import httpx
        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            resp = await client.get(
                self.SEARCH_URL,
                params={"keyword": query, "type": "news", "page": 1},
                headers={
                    "User-Agent": self._random_ua(),
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                    "Referer": "https://www.sohu.com/",
                }
            )
            resp.raise_for_status()

        return self._parse_results(resp.text)

    def _extract_query(self) -> str:
        """从 URL 或名称提取搜索词"""
        name = self.name.replace("搜狐-", "").replace("搜狐·", "")
        mapping = {
            "家电": "家电行业",
        }
        return mapping.get(name, name)

    def _parse_results(self, html: str) -> List[dict]:
        soup = BeautifulSoup(html, "lxml")
        articles = []

        # 搜狐搜索结果行
        items = soup.select(".search-list .search-item, .result .item, .news-item")
        if not items:
            items = soup.select("h3 a, .vrTitle a")

        for item in items:
            # 找标题链接
            title_el = item.select_one("h3 a, .title a, a[data-mdurl]")
            if not title_el:
                title_el = item if item.name == "a" else item.select_one("a")

            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            link = title_el.get("href", "") or title_el.get("data-mdurl", "")

            # 清洗链接
            if link and not link.startswith("http"):
                link = urljoin("https://www.sohu.com", link)

            # 找摘要
            summary_el = item.select_one(".summary, .des, .abstract, p")
            summary = summary_el.get_text(strip=True) if summary_el else ""

            # 找时间
            time_el = item.select_one(".time, .date, span.time")
            time_text = time_el.get_text(strip=True) if time_el else ""

            if title and link:
                articles.append(self.normalize({
                    "title": title,
                    "url": link,
                    "raw_html": summary,
                    "published_at": datetime.now(),
                }))

        return articles
