"""外部情报平台 — 预警 API"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from database import get_db

router = APIRouter(tags=["alerts"])


@router.get("/alerts")
def list_alerts(
    brand_id: int = Query(None),
    priority: str = Query(None, description="P0,P1,P2,P3"),
    category: str = Query(None),
    status: str = Query("pending", description="pending,confirmed,closed,snoozed"),
    keyword: str = Query(None, description="标题/摘要搜索"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """预警列表（Kanban 数据源）"""
    conditions = ["1=1"]
    params = {}

    if brand_id:
        conditions.append("(a.brand_id = :brand_id OR a.brand_id IS NULL)")
        params["brand_id"] = brand_id

    if priority:
        priorities = [p.strip() for p in priority.split(",")]
        conditions.append("a.priority IN :priorities")
        params["priorities"] = tuple(priorities)

    if category:
        conditions.append("a.category = :category")
        params["category"] = category

    if status:
        statuses = [s.strip() for s in status.split(",")]
        conditions.append("a.status IN :statuses")
        params["statuses"] = tuple(statuses)

    if keyword:
        conditions.append("(a.title LIKE :kw OR a.summary LIKE :kw OR art.title LIKE :kw)")
        params["kw"] = f"%{keyword}%"

    where = " AND ".join(conditions)
    offset = (page - 1) * page_size

    count = db.execute(
        text(f"SELECT COUNT(*) FROM intel_alerts a JOIN intel_articles art ON a.article_id = art.id WHERE {where}"), params
    ).scalar()

    rows = db.execute(text(f"""
        SELECT a.*,
               art.title AS article_title,
               art.url AS article_url,
               art.published_at AS article_published_at,
               s.name AS source_name
        FROM intel_alerts a
        JOIN intel_articles art ON a.article_id = art.id
        JOIN intel_sources s ON art.source_id = s.id
        WHERE {where}
        ORDER BY
          FIELD(a.priority, 'P0','P1','P2','P3'),
          a.created_at DESC
        LIMIT :limit OFFSET :offset
    """), {**params, "limit": page_size, "offset": offset}).mappings().all()

    return {
        "total": count,
        "page": page,
        "page_size": page_size,
        "items": [dict(r) for r in rows],
    }


@router.get("/alerts/stats")
def alert_stats(brand_id: int = Query(None), db: Session = Depends(get_db)):
    """预警统计卡数据"""
    params = {}
    brand_filter = ""
    if brand_id:
        brand_filter = "WHERE brand_id = :brand_id"
        params["brand_id"] = brand_id

    today_new = db.execute(text(f"""
        SELECT COUNT(*) FROM intel_alerts
        {brand_filter}
        {'AND' if brand_filter else 'WHERE'} DATE(created_at) = CURDATE()
    """), params).scalar()

    p0_count = db.execute(text(f"""
        SELECT COUNT(*) FROM intel_alerts
        {brand_filter}
        {'AND' if brand_filter else 'WHERE'} priority = 'P0' AND status = 'pending'
    """), params).scalar()

    pending_count = db.execute(text(f"""
        SELECT COUNT(*) FROM intel_alerts
        {brand_filter}
        {'AND' if brand_filter else 'WHERE'} status = 'pending'
    """), params).scalar()

    return {
        "today_new": today_new or 0,
        "p0_count": p0_count or 0,
        "pending_count": pending_count or 0,
    }


@router.put("/alerts/{alert_id}/status")
def update_alert_status(
    alert_id: int,
    status: str = Query(..., description="confirmed,closed,snoozed"),
    db: Session = Depends(get_db),
):
    """更新预警状态（确认/关闭/稍后处理）"""
    if status not in ("confirmed", "closed", "snoozed"):
        return {"error": "invalid status"}

    closed_at = datetime.now() if status == "closed" else None
    db.execute(text("""
        UPDATE intel_alerts
        SET status = :status, closed_at = :closed_at
        WHERE id = :id
    """), {"status": status, "closed_at": closed_at, "id": alert_id})
    db.commit()
    return {"ok": True, "id": alert_id, "status": status}


@router.get("/alerts/external")
def external_alerts(
    brand_id: int = Query(...),
    db: Session = Depends(get_db),
):
    """
    供品牌沙盘 Tab3 调用的外部预警接口。
    只返回 P0 + 分类明确的 pending 预警。
    """
    rows = db.execute(text("""
        SELECT a.id, a.title, a.summary, a.category, a.priority,
               a.keywords, a.alert_reason, a.score, a.created_at,
               art.title AS article_title, art.url AS article_url,
               s.name AS source_name
        FROM intel_alerts a
        JOIN intel_articles art ON a.article_id = art.id
        JOIN intel_sources s ON art.source_id = s.id
        WHERE a.brand_id = :brand_id
          AND a.priority IN ('P0', 'P1')
          AND a.status = 'pending'
          AND a.category IN ('风险预警', '增长机会')
        ORDER BY a.priority = 'P0' DESC, a.score DESC
        LIMIT 20
    """), {"brand_id": brand_id}).mappings().all()
    return [dict(r) for r in rows]
