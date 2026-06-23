"""外部情报平台 — FastAPI 入口"""

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import sources, articles, alerts
from scheduler import start_scheduler, stop_scheduler

app = FastAPI(
    title="IntelPulse · 脉讯 — 外部情报收集与预警平台",
    description="多源情报采集 · 自动分析 · 分级预警 · 看板",
    version="0.2.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 路由
app.include_router(sources.router, prefix="/api")
app.include_router(articles.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "intelpulse", "version": "0.2.0"}


@app.on_event("startup")
def startup():
    """启动时初始化数据库 + 启动定时采集"""
    try:
        init_db()
        print("[OK] 数据库表初始化完成")
    except Exception as e:
        print(f"[WARN] 数据库连接失败，跳过建表: {e}")
        print("[INFO] 请确认 MySQL 已启动，或用 schema.sql 手动建库")

    try:
        start_scheduler()
    except Exception as e:
        print(f"[WARN] 调度器启动失败: {e}")


@app.on_event("shutdown")
def shutdown():
    stop_scheduler()


# 前端静态文件 — 必须放在所有路由注册之后
app.mount("/", StaticFiles(directory="web", html=True), name="web")


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8100, reload=True)
