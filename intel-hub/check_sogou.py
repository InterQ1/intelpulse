"""搜狗反爬自动检测 + 恢复后自动拉取"""
import asyncio, httpx, time
from bs4 import BeautifulSoup

async def check():
    async with httpx.AsyncClient(verify=False, timeout=15, follow_redirects=True) as c:
        r = await c.get("https://news.sogou.com/news",
            params={"query": "美的"},
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"})
        if "antispider" in r.text.lower() or "验证码" in r.text:
            return False
        soup = BeautifulSoup(r.text, 'lxml')
        items = soup.select(".news-list li, .results .vrwrap, .rb")
        return len(items) > 0

async def main():
    while True:
        ok = await check()
        now = time.strftime("%H:%M:%S")
        if ok:
            print(f"[{now}] ✅ 搜狗已恢复！")
            # 触发全量采集
            import httpx as hx
            async with hx.AsyncClient(timeout=10) as c:
                r = await c.post("http://127.0.0.1:8100/api/sources/13/crawl")
                print(f"  触发美的采集: {r.json().get('articles_new',0)}篇")
            break
        else:
            print(f"[{now}] ⛔ 仍在反爬")
        await asyncio.sleep(600)  # 每10分钟检测一次

if __name__ == "__main__":
    asyncio.run(main())
