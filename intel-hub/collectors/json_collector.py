"""外部情报平台 — JSON API 采集器 (适用于有搜索 API 的平台)"""

import json
from datetime import datetime
from typing import List, Optional

from .base import BaseCollector


class JsonApiCollector(BaseCollector):
    """
    通用 JSON API 采集器。
    子类覆写 `build_request()` 和 `parse_response(json_data)`。
    适用于雪球、知乎搜索 API 等。
    """

    # 子类覆写
    API_URL: str = ""
    PARAMS: dict = {}
    HEADERS: dict = {}

    async def fetch(self) -> List[dict]:
        url = self.API_URL or self.url
        headers = {**self.HEADERS}
        headers.setdefault("User-Agent", self._random_ua())
        headers.setdefault("Accept", "application/json, text/plain, */*")
        headers.setdefault("Accept-Language", "zh-CN,zh;q=0.9")

        params = self.build_request()

        import httpx
        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()

            try:
                data = resp.json()
            except json.JSONDecodeError:
                # 可能是 HTML（被重定向到登录页等）
                raise ValueError(f"JSON 解析失败 [{self.name}]，返回非 JSON：{resp.text[:200]}")

        return self.parse_response(data)

    def build_request(self) -> dict:
        """子类覆写：构建请求参数"""
        return {**self.PARAMS}

    def parse_response(self, data: dict) -> List[dict]:
        """子类必须覆写：从 JSON 中提取文章列表"""
        raise NotImplementedError

    def _make_article(self, title: str, url: str, summary: str = "",
                      published_at: Optional[datetime] = None) -> dict:
        """快捷构造标准化文章"""
        return self.normalize({
            "title": title.strip(),
            "url": url,
            "raw_html": summary,
            "published_at": published_at or datetime.now(),
        })
