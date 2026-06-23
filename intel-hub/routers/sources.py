"""外部情报平台 — 信源管理 API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from database import get_db, engine
from collectors import create_collector

router = APIRouter(tags=["sources"])


@router.get("/sources")
def list_sources(db: Session = Depends(get_db)):
    """列出所有信源（含最近采集状态）"""
    rows = db.execute(text("""
        SELECT s.*,
               COALESCE(l.status, 'never') AS last_status,
               l.finished_at AS last_finished_at,
               l.articles_new AS last_new
        FROM intel_sources s
        LEFT JOIN intel_crawl_logs l
          ON l.id = (
            SELECT id FROM intel_crawl_logs
            WHERE source_id = s.id
            ORDER BY finished_at DESC LIMIT 1
          )
        ORDER BY s.is_active DESC, s.id
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/sources/status")
def source_status(db: Session = Depends(get_db)):
    """信源健康概览"""
    total = db.execute(text("SELECT COUNT(*) FROM intel_sources WHERE is_active=1")).scalar()
    recent_fail = db.execute(text("""
        SELECT COUNT(DISTINCT source_id) FROM intel_crawl_logs
        WHERE status = 'failed' AND finished_at > NOW() - INTERVAL 24 HOUR
    """)).scalar()
    return {
        "active_sources": total,
        "failing_sources": recent_fail,
        "status": "green" if recent_fail == 0 else ("yellow" if recent_fail < total * 0.3 else "red"),
    }


@router.get("/sources/{source_id}")
def get_source(source_id: int, db: Session = Depends(get_db)):
    row = db.execute(
        text("SELECT * FROM intel_sources WHERE id = :id"),
        {"id": source_id}
    ).mappings().first()
    if not row:
        return {"error": "not found"}
    return dict(row)


@router.post("/sources/{source_id}/crawl")
async def crawl_source(source_id: int, db: Session = Depends(get_db)):
    """手动触发单信源采集"""
    row = db.execute(
        text("SELECT * FROM intel_sources WHERE id = :id"),
        {"id": source_id}
    ).mappings().first()
    if not row:
        return {"error": "source not found"}

    from scheduler import crawl_and_analyze
    result = await crawl_and_analyze(dict(row), db)
    return result

