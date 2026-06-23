"""外部情报平台 — 定时调度器（asyncio 原生循环，无外部依赖）"""

import asyncio
import json
from datetime import datetime
from sqlalchemy import text

from database import SessionLocal


# ---- 核心采集+分析管道 ----

async def crawl_and_analyze(source_record: dict, db=None) -> dict:
    """
    单信源采集 + 分析全管道：
      ① 创建采集器 → fetch 文章
      ② 去重 → 入库 intel_articles
      ③ 品牌匹配 → 写入 intel_article_brands
      ④ 规则评分 → 生成 intel_alerts
      ⑤ 记录采集日志 → intel_crawl_logs
    """
    source_id = source_record["id"]
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    log_id = None
    try:
        from collectors import create_collector
        from analyzers import analyze_article

        def _normalize_title(t: str) -> str:
            """标准化标题用于去重"""
            import re
            t = t.strip().lower()
            t = re.sub(r'[【】\[\]「」\s]+', '', t)
            return t[:80]  # 前80字足够判断

        # 开始采集日志
        result = db.execute(text("""
            INSERT INTO intel_crawl_logs (source_id, started_at, status)
            VALUES (:sid, NOW(), 'failed')
        """), {"sid": source_id})
        db.commit()
        log_id = result.lastrowid

        # ① 创建采集器并拉取
        collector = create_collector(source_record)
        articles = await collector.fetch()

        if not articles:
            db.execute(text("""
                UPDATE intel_crawl_logs
                SET finished_at = NOW(), articles_found = 0, articles_new = 0, status = 'success'
                WHERE id = :id
            """), {"id": log_id})
            db.commit()
            return {"source_id": source_id, "articles_found": 0, "articles_new": 0, "status": "empty"}

        new_count = 0
        alert_count = 0

        # 领域关键词白名单（只保留电商/家电/家居/供应链相关）
        DOMAIN_KEYWORDS = [
            "家电","家居","建材","电商","零售","消费","电器","空调","冰箱","洗衣",
            "扫地","马桶","卫浴","家具","厨具","锅","刀具","保温","供应链","芯片",
            "传感器","电机","以旧换新","补贴","能效","带货","直播","618","双11",
            "出海","跨境","智能家居","全屋","美的","海尔","格力","苏泊尔","九阳",
            "小熊","摩飞","戴森","方太","老板","华帝","小米","华为","科沃斯","石头",
            "追觅","箭牌","九牧","恒洁","科勒","TOTO","欧派","索菲亚","顾家",
            "芝华仕","林氏","双立人","爱仕达","飞利浦","淘宝","天猫","拼多多",
            "抖音","快手","小红书","京东","快递","物流","仓储","装修","楼盘",
        ]

        for art in articles:
            # 领域过滤：标题不含任何白名单关键词 → 跳过
            title = art.get("title", "")
            if not any(kw in title for kw in DOMAIN_KEYWORDS):
                continue

            # ② 去重（URL + 标题）
            existing = db.execute(text("""
                SELECT id, status FROM intel_articles WHERE url_hash = :uh
            """), {"uh": art["url_hash"]}).mappings().first()
            if existing:
                continue

            # 标题去重：标准化后比对前 80 字
            norm_title = _normalize_title(art.get("title", ""))
            if norm_title:
                dup = db.execute(text("""
                    SELECT id FROM intel_articles
                    WHERE LEFT(REPLACE(LOWER(TRIM(title)), ' ', ''), 80) = :nt
                    LIMIT 1
                """), {"nt": norm_title}).mappings().first()
                if dup:
                    continue

            # 入库文章
            result = db.execute(text("""
                INSERT INTO intel_articles (source_id, url, url_hash, title, raw_html,
                    clean_text, published_at, crawled_at, status)
                VALUES (:source_id, :url, :url_hash, :title, :raw_html,
                    :clean_text, :published_at, :crawled_at, 'new')
            """), {
                "source_id": art["source_id"],
                "url": art.get("url", ""),
                "url_hash": art["url_hash"],
                "title": art.get("title", ""),
                "raw_html": art.get("raw_html", ""),
                "clean_text": art.get("clean_text", art.get("title", "")),
                "published_at": art.get("published_at", datetime.now()),
                "crawled_at": art.get("crawled_at", datetime.now()),
            })
            db.commit()
            article_id = result.lastrowid
            new_count += 1

            # ③ 品牌匹配
            analysis = analyze_article(art)
            for bm in analysis.get("brand_matches", []):
                db.execute(text("""
                    INSERT IGNORE INTO intel_article_brands (article_id, brand_id, match_keyword, relevance_score)
                    VALUES (:aid, :bid, :kw, :rel)
                """), {
                    "aid": article_id,
                    "bid": bm["brand_id"],
                    "kw": bm["keyword"],
                    "rel": bm["relevance"],
                })

            # ④ 生成预警（分数 ≥ P2 阈值才入库）
            alert = analysis.get("alert", {})
            if alert.get("score", 0) >= 25:
                brand_ids = [bm["brand_id"] for bm in analysis["brand_matches"]]
                for bid in (brand_ids if brand_ids else [None]):
                    db.execute(text("""
                        INSERT INTO intel_alerts (article_id, brand_id, title, summary,
                            category, priority, sentiment, keywords, alert_reason, score, status, created_at)
                        VALUES (:article_id, :brand_id, :title, :summary,
                            :category, :priority, :sentiment, :keywords, :alert_reason, :score, 'pending', NOW())
                    """), {
                        "article_id": article_id,
                        "brand_id": bid,
                        "title": art.get("title", "")[:256],
                        "summary": art.get("clean_text", "")[:500],
                        "category": alert.get("category", "行业动态"),
                        "priority": alert.get("priority", "P3"),
                        "sentiment": alert.get("sentiment", "neutral"),
                        "keywords": json.dumps(alert.get("keywords", []), ensure_ascii=False),
                        "alert_reason": alert.get("alert_reason", ""),
                        "score": alert.get("score", 0),
                    })
                alert_count += 1

            # 更新文章状态
            db.execute(text("""
                UPDATE intel_articles SET status = 'analyzed' WHERE id = :id
            """), {"id": article_id})

        db.commit()

        # ⑤ 记录采集成功
        db.execute(text("""
            UPDATE intel_crawl_logs
            SET finished_at = NOW(), articles_found = :found, articles_new = :new,
                status = :status
            WHERE id = :id
        """), {
            "found": len(articles),
            "new": new_count,
            "status": "success",
            "id": log_id,
        })

        # 更新信源 last_crawl_at
        db.execute(text("""
            UPDATE intel_sources SET last_crawl_at = NOW() WHERE id = :sid
        """), {"sid": source_id})
        db.commit()

        return {
            "source_id": source_id,
            "source_name": source_record.get("name", ""),
            "articles_found": len(articles),
            "articles_new": new_count,
            "alerts_generated": alert_count,
            "status": "success",
        }

    except Exception as e:
        if log_id:
            db.execute(text("""
                UPDATE intel_crawl_logs
                SET finished_at = NOW(), status = 'failed', error_message = :err
                WHERE id = :id
            """), {"err": str(e)[:1000], "id": log_id})
            db.commit()
        return {
            "source_id": source_id,
            "source_name": source_record.get("name", ""),
            "status": "failed",
            "error": str(e)[:200],
        }
    finally:
        if close_db:
            db.close()


async def crawl_all_sources():
    """定时任务：只采集到期信源"""
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT * FROM intel_sources
            WHERE is_active = 1
              AND (last_crawl_at IS NULL
                   OR TIMESTAMPDIFF(SECOND, last_crawl_at, NOW()) >= crawl_interval)
            ORDER BY last_crawl_at IS NULL DESC, last_crawl_at ASC
        """)).mappings().all()

        if not rows:
            return {"status": "no sources due"}

        results = []
        for i, row in enumerate(rows):
            source = dict(row)
            # 信源间延迟 3 秒，防止搜狗反爬
            if i > 0:
                await asyncio.sleep(3)
            try:
                result = await crawl_and_analyze(source, db)
                results.append(result)
            except Exception as e:
                results.append({
                    "source_id": source["id"],
                    "source_name": source["name"],
                    "status": "failed",
                    "error": str(e)[:200],
                })

        return results
    finally:
        db.close()


# ---- 原生 asyncio 定时循环 ----

_loop_task = None


async def _scheduler_loop():
    """每 5 分钟检查一次到期信源"""
    # 启动后先等 10 秒让服务就绪
    await asyncio.sleep(10)
    print("[调度器] 开始定时采集循环")
    while True:
        try:
            result = await crawl_all_sources()
            if isinstance(result, dict) and result.get("status") == "no sources due":
                pass  # 静默
            elif isinstance(result, list):
                success = sum(1 for r in result if r.get("status") == "success")
                empty = sum(1 for r in result if r.get("status") == "empty")
                failed = sum(1 for r in result if r.get("status") == "failed")
                if success or failed:
                    print(f"[调度器] 完成: {success}成功 {empty}空 {failed}失败")
        except Exception as e:
            print(f"[调度器] 异常: {e}")
        await asyncio.sleep(300)  # 5 分钟


def start_scheduler():
    """启动定时采集（在 FastAPI startup 事件中调用）"""
    global _loop_task
    _loop_task = asyncio.create_task(_scheduler_loop())
    print("[OK] 采集调度器已启动 (每 5 分钟检查到期信源)")


def stop_scheduler():
    global _loop_task
    if _loop_task:
        _loop_task.cancel()
