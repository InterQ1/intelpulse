"""外部情报平台 — 搜狗新闻搜索采集器"""

import re
from datetime import datetime
from typing import List
from urllib.parse import unquote

from bs4 import BeautifulSoup

from .base import BaseCollector


class SogouNewsCollector(BaseCollector):
    """
    搜狗新闻搜索采集器。

    URL: https://news.sogou.com/news?query=美的集团&page=1
    返回服务端渲染 HTML，爬虫友好。
    """

    SEARCH_URL = "https://news.sogou.com/news"

    async def fetch(self) -> List[dict]:
        query = self._extract_query()

        import httpx
        import asyncio

        # 请求前随机延迟
        delay = 1 + (hash(query) % 3)
        await asyncio.sleep(delay)

        async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                       verify=False) as client:
            resp = await client.get(
                self.SEARCH_URL,
                params={"query": query, "page": 1},
                headers={
                    "User-Agent": self._random_ua(),
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                    "Referer": "https://www.sogou.com/",
                }
            )
            resp.raise_for_status()

        articles = self._parse_results(resp.text)
        # 解析腾讯跳转链接，拿到真实原文 URL
        articles = await self._resolve_redirects(articles)
        return articles

    def _extract_query(self) -> str:
        name = self.name.replace("搜狗新闻-", "").replace("搜狗·", "")
        mapping = {
            "美的": "美的集团",
            "九阳": "九阳股份",
            "苏泊尔": "苏泊尔电器",
            "小熊": "小熊电器",
            "摩菲": "摩飞电器",
            "家电": "家电行业 小家电",
        }
        return mapping.get(name, name)

    def _parse_results(self, html: str) -> List[dict]:
        soup = BeautifulSoup(html, "lxml")
        articles = []

        # 搜狗新闻搜索结果容器（PC + 移动端）
        items = soup.select(".news-list li, .results .vrwrap, .rb, h3 a")
        if not items:
            items = soup.select("li a[href*='id='], .result a")

        for item in items:
            # 兼容两种 HTML 结构：容器元素 或 直接的 a 标签
            if item.name == "a":
                title_el = item
            else:
                title_el = item.select_one("h3 a, .vrTitle a, a")
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")

            # 搜狗新闻链接处理优先级：
            # 1) data-url / data-ourl = 原始来源链接（最优先）
            real_url = (title_el.get("data-url", "") or
                       title_el.get("data-ourl", "") or
                       title_el.get("data-src", ""))
            if real_url and real_url.startswith("http"):
                link = real_url
            # 2) /link?url=... 搜狗跳转 → 解出真实 URL
            elif link.startswith("/link?") or "sogou.com/link?" in link:
                match = re.search(r'url=([^&]+)', link)
                if match:
                    from urllib.parse import unquote
                    link = unquote(match.group(1))
            # 3) 腾讯/qq 聚合页 → 尝试从页面其他元素找原文链接
            elif "qq.com" in link or "view.inews" in link:
                # 找同一 item 里的"原文"或来源链接
                source_link = item.select_one("a.source, .from a, cite a, a[data-realurl]")
                if source_link:
                    sl = source_link.get("href", "") or source_link.get("data-realurl", "")
                    if sl and sl.startswith("http"):
                        link = sl
            # 4) 补全相对路径
            elif link.startswith("./"):
                link = "https://news.sogou.com/news/" + link[2:]
            elif link.startswith("/"):
                link = "https://www.sogou.com" + link

            # 找摘要
            summary_el = item.select_one(".star-wiki, .summary, .txt-info, p")
            summary = summary_el.get_text(strip=True) if summary_el else ""

            # 找来源和时间
            source_el = item.select_one(".source, .s-p, .news-from, .cite")
            source_text = source_el.get_text(strip=True) if source_el else ""

            # 过滤搜索建议链接（如 ?keyword=美的集团待遇，不是新闻）
            if link.startswith("?keyword="):
                continue

            if title and link:
                articles.append(self.normalize({
                    "title": title,
                    "url": link,
                    "raw_html": summary or source_text,
                    "published_at": self._parse_relative_time(source_text),
                }))

        return articles

    async def _resolve_redirects(self, articles: List[dict]) -> List[dict]:
        """对腾讯系/中间跳转链接，跟踪重定向拿到真实 URL"""
        import httpx
        urls_to_resolve = []
        for i, art in enumerate(articles):
            url = art.get("url", "")
            if any(k in url for k in ("view.inews.qq.com", "so.html5.qq.com",
                                        "sogou.com/link", "/link?")):
                urls_to_resolve.append(i)

        if not urls_to_resolve:
            return articles

        async with httpx.AsyncClient(timeout=10, follow_redirects=True,
                                       verify=False) as client:
            for i in urls_to_resolve:
                try:
                    url = articles[i]["url"]
                    resp = await client.get(url, headers={
                        "User-Agent": self._random_ua(),
                        "Accept": "text/html",
                    })
                    final_url = str(resp.url)
                    # 跳过搜索容器页
                    if "so.html5.qq.com" in final_url or "search_news" in final_url:
                        articles[i] = None
                    elif final_url != url:
                        articles[i]["url"] = final_url
                        articles[i]["url_hash"] = self._hash_url(final_url)
                except Exception:
                    pass

        return [a for a in articles if a is not None]

    @staticmethod
    def _parse_relative_time(text: str) -> datetime:
        """尝试从文本提取时间，如 '2小时前'、'2026-06-16'"""
        now = datetime.now()
        m = re.search(r'(\d+)\s*小时前', text)
        if m:
            from datetime import timedelta
            return now - timedelta(hours=int(m.group(1)))
        m = re.search(r'(\d+)\s*分钟前', text)
        if m:
            from datetime import timedelta
            return now - timedelta(minutes=int(m.group(1)))
        m = re.search(r'(\d+)\s*天前', text)
        if m:
            from datetime import timedelta
            return now - timedelta(days=int(m.group(1)))
        m = re.search(r'(\d{4}-\d{2}-\d{2})', text)
        if m:
            try:
                return datetime.strptime(m.group(1), "%Y-%m-%d")
            except ValueError:
                pass
        return now
