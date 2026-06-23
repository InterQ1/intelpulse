"""外部情报平台 — 搜狗微信采集器"""

import re
import random
import time
from datetime import datetime
from typing import List
from urllib.parse import quote

from bs4 import BeautifulSoup

from .base import BaseCollector


class WechatCollector(BaseCollector):
    """
    通过搜狗微信搜索采集公众号文章。

    限制：
      - 搜狗反爬严格，需低频（≥60min）+ 随机延迟
      - 仅返回搜索结果页列表，不保证全量
      - 验证码出现时自动退避
    """

    SEARCH_URL = "https://weixin.sogou.com/weixin"

    async def fetch(self) -> List[dict]:
        articles = []

        # 从 URL 中提取 query 参数，或直接用 name
        query = self._extract_query()

        params = {
            "type": "2",
            "query": query,
            "ie": "utf8",
        }

        headers = {
            "User-Agent": self._random_ua(),
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://weixin.sogou.com/",
        }

        import asyncio
        import httpx

        # 请求前随机延迟（避免触发反爬）
        delay = random.uniform(2, 8)
        await asyncio.sleep(delay)

        try:
            async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
                resp = await client.get(
                    self.SEARCH_URL,
                    params=params,
                    headers=headers,
                )

                if "请输入验证码" in resp.text or "antispider" in resp.text.lower():
                    raise RuntimeError(f"搜狗微信触发验证码 [{self.name}]，跳过本轮")

                if resp.status_code != 200:
                    raise RuntimeError(f"搜狗微信返回 {resp.status_code} [{self.name}]")

                articles = self._parse_results(resp.text)

        except Exception as e:
            raise RuntimeError(f"搜狗微信采集失败 [{self.name}]: {e}") from e

        return articles

    def _extract_query(self) -> str:
        """从 URL 中提取搜索关键词"""
        match = re.search(r'[?&]query=([^&]+)', self.url)
        if match:
            from urllib.parse import unquote
            return unquote(match.group(1))
        return self.name.replace("搜狗微信-", "")

    def _parse_results(self, html: str) -> List[dict]:
        soup = BeautifulSoup(html, "lxml")
        articles = []
        items = soup.select(".news-box .news-list li, .news-list2 li, ul.news-list2 li")

        if not items:
            items = soup.select(".txt-box")

        for item in items:
            title_el = item.select_one("h3 a, .txt-box h3 a")
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")

            # 提取摘要
            summary_el = item.select_one(".txt-info, .s-p")
            summary = summary_el.get_text(strip=True) if summary_el else ""

            # 提取来源和时间
            source_el = item.select_one(".s-p, .s2")
            source_text = source_el.get_text(strip=True) if source_el else ""

            if title and link:
                articles.append(self.normalize({
                    "title": title,
                    "url": link,
                    "raw_html": summary,
                    "published_at": datetime.now(),  # 搜狗不提供精确时间
                }))

        return articles
