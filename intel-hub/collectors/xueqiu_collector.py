"""外部情报平台 — 雪球搜索采集器"""

import re
from datetime import datetime
from typing import List

from .json_collector import JsonApiCollector


class XueqiuCollector(JsonApiCollector):
    """
    雪球搜索 API 采集器。

    使用雪球站内搜索 API，采集品牌相关帖子和新闻。
    """

    API_URL = "https://xueqiu.com/query/v1/search/web/search.json"

    async def fetch(self) -> List[dict]:
        # 雪球要求先访问首页获取 cookie，再调 API
        import httpx
        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            # ① 获取 cookie
            await client.get(
                "https://xueqiu.com/",
                headers={
                    "User-Agent": self._random_ua(),
                    "Accept": "text/html,application/xhtml+xml",
                }
            )
            # ② 调搜索 API
            query = self._extract_query()
            params = {"q": query, "page": 1, "size": 20}
            headers = {
                "User-Agent": self._random_ua(),
                "Accept": "application/json",
                "Referer": "https://xueqiu.com/",
            }
            resp = await client.get(self.API_URL, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        return self.parse_response(data)

    def _extract_query(self) -> str:
        """从 URL 提取搜索关键词，如 '雪球-美的' → '美的集团'"""
        name = self.name.replace("雪球-", "").replace("雪球·", "")
        # 映射简称到完整搜索词
        mapping = {
            "美的": "美的集团",
            "九阳": "九阳股份",
            "苏泊尔": "苏泊尔",
            "小熊": "小熊电器",
            "摩菲": "摩飞电器",
        }
        return mapping.get(name, name)

    def parse_response(self, data: dict) -> List[dict]:
        articles = []
        items = data.get("list", [])

        for item in items:
            text = item.get("text", item.get("description", ""))
            title = item.get("title", "")
            if not title and text:
                # 用正文前 60 字做标题
                clean = re.sub(r'<[^>]+>', '', text)
                title = clean[:80] + ("..." if len(clean) > 80 else "")

            # 提取链接
            target = item.get("target", item.get("id", ""))
            if target:
                url = f"https://xueqiu.com{target}" if target.startswith("/") else \
                      f"https://xueqiu.com/statuses/{target}" if target.isdigit() else target
            else:
                url = ""

            if title and url:
                articles.append(self._make_article(
                    title=title,
                    url=url,
                    summary=re.sub(r'<[^>]+>', '', text)[:200],
                    published_at=self._parse_time(item.get("created_at")),
                ))

        return articles

    @staticmethod
    def _parse_time(ts) -> datetime:
        """解析雪球时间戳（毫秒）"""
        if ts and isinstance(ts, (int, float)):
            return datetime.fromtimestamp(ts / 1000)
        return datetime.now()
