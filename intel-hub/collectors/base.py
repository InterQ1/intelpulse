"""外部情报平台 — 采集器基类"""

import hashlib
import random
import time
from datetime import datetime
from abc import ABC, abstractmethod
from typing import List, Optional

import httpx

from config import USER_AGENTS, SSL_VERIFY


class BaseCollector(ABC):
    """采集器基类，所有采集器继承此类"""

    def __init__(self, source_record: dict):
        """
        source_record: 数据库中 intel_sources 的一行，包含:
          id, name, type, url, crawl_interval, source_weight, is_active
        """
        self.source_id = source_record["id"]
        self.name = source_record["name"]
        self.url = source_record.get("url", "")
        self.source_weight = source_record.get("source_weight", "industry")

    # ---- 子类必须实现 ----

    @abstractmethod
    async def fetch(self) -> List[dict]:
        """
        从信源拉取文章列表。
        返回 list[dict]，每个 dict 包含:
          - title: str
          - url: str
          - raw_html: str (可选)
          - published_at: datetime (可选)
        """
        ...

    # ---- 子类可选覆写 ----

    async def parse(self, raw) -> List[dict]:
        """如果 fetch 返回原始数据，在这里解析为文章列表"""
        return raw

    # ---- 公共方法 ----

    def _random_ua(self) -> str:
        return random.choice(USER_AGENTS)

    def _hash_url(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()

    async def _get(self, url: str, **kwargs) -> httpx.Response:
        """带 UA 轮换的 GET 请求"""
        headers = kwargs.pop("headers", {})
        headers.setdefault("User-Agent", self._random_ua())
        headers.setdefault("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
        headers.setdefault("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8")

        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=SSL_VERIFY) as client:
            resp = await client.get(url, headers=headers, **kwargs)
            resp.raise_for_status()
            return resp

    @staticmethod
    def _retry_sleep(attempt: int):
        """指数退避: 1min → 5min → 30min"""
        delays = [60, 300, 1800]
        t = delays[min(attempt, len(delays) - 1)]
        time.sleep(t)

    def normalize(self, article: dict) -> dict:
        """补全字段，统一输出格式"""
        article.setdefault("raw_html", "")
        article.setdefault("published_at", datetime.now())
        article["url_hash"] = self._hash_url(article["url"])
        article["source_id"] = self.source_id
        article["crawled_at"] = datetime.now()
        return article
