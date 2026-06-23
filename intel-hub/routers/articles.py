"""外部情报平台 — 文章 API"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from database import get_db

router = APIRouter(tags=["articles"])


@router.get("/articles")
def list_articles(
    brand_id: int = Query(None),
    source_id: int = Query(None),
    priority: str = Query(None, description="P0,P1,P2,P3"),
    status: str = Query(None),
    keyword: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """情报文章列表（支持筛选 + 分页）"""
    conditions = []
    params = {}

    if brand_id:
        conditions.append(
            "EXISTS (SELECT 1 FROM intel_article_brands ab "
            "WHERE ab.article_id = a.id AND ab.brand_id = :brand_id)"
        )
        params["brand_id"] = brand_id

    if source_id:
        conditions.append("a.source_id = :source_id")
        params["source_id"] = source_id

    if priority:
        priorities = [p.strip() for p in priority.split(",")]
        conditions.append(
            "EXISTS (SELECT 1 FROM intel_alerts alt "
            "WHERE alt.article_id = a.id AND alt.priority IN :priorities)"
        )
        params["priorities"] = tuple(priorities)

    if status:
        conditions.append("a.status = :status")
        params["status"] = status

    if keyword:
        conditions.append("(a.title LIKE :kw OR a.clean_text LIKE :kw)")
        params["kw"] = f"%{keyword}%"

    where = " AND ".join(conditions) if conditions else "1=1"
    offset = (page - 1) * page_size

    count = db.execute(
        text(f"SELECT COUNT(*) FROM intel_articles a WHERE {where}"), params
    ).scalar()

    rows = db.execute(text(f"""
        SELECT a.*, s.name AS source_name
        FROM intel_articles a
        JOIN intel_sources s ON a.source_id = s.id
        WHERE {where}
        ORDER BY a.published_at DESC
        LIMIT :limit OFFSET :offset
    """), {**params, "limit": page_size, "offset": offset}).mappings().all()

    return {
        "total": count,
        "page": page,
        "page_size": page_size,
        "items": [dict(r) for r in rows],
    }


@router.get("/articles/{article_id}")
def get_article(article_id: int, db: Session = Depends(get_db)):
    """单篇文章详情 + 关联品牌 + 预警"""
    row = db.execute(text("""
        SELECT a.*, s.name AS source_name
        FROM intel_articles a
        JOIN intel_sources s ON a.source_id = s.id
        WHERE a.id = :id
    """), {"id": article_id}).mappings().first()
    if not row:
        return {"error": "not found"}

    brands = db.execute(text("""
        SELECT ab.* FROM intel_article_brands ab
        WHERE ab.article_id = :id
    """), {"id": article_id}).mappings().all()

    alerts = db.execute(text("""
        SELECT * FROM intel_alerts WHERE article_id = :id
    """), {"id": article_id}).mappings().all()

    return {
        **dict(row),
        "brands": [dict(b) for b in brands],
        "alerts": [dict(a) for a in alerts],
    }


@router.get("/feed")
def feed(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """实时情报流"""
    rows = db.execute(text("""
        SELECT a.id, a.title, a.url, a.published_at,
               s.name AS source_name,
               alt.priority, alt.category, alt.score
        FROM intel_articles a
        JOIN intel_sources s ON a.source_id = s.id
        LEFT JOIN intel_alerts alt ON a.id = alt.article_id
        ORDER BY a.published_at DESC
        LIMIT :limit
    """), {"limit": limit}).mappings().all()
    return [dict(r) for r in rows]
