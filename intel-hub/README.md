# 外部情报收集与预警平台 · Intel Hub

> 多源情报采集 · 自动分析 · 分级预警 · Kanban 看板

## 快速启动

### 1. 环境要求

- Python 3.10+
- MySQL 8.0+
- （可选）Homebrew 的 Python 不要用——见下方故障速查

### 2. 建库

```bash
mysql -u root < schema.sql
```

### 3. 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. 启动

```bash
# ① 确认 MySQL 已启动（3306）
# ② 启动 API + 前端
python3 main.py
```

打开 http://127.0.0.1:8100 查看 Kanban 看板。
API 文档：http://127.0.0.1:8100/docs

### 5. 手动触发采集

```bash
# 列出信源
curl http://127.0.0.1:8100/api/sources

# 触发 36氪（id=1）采集
curl -X POST http://127.0.0.1:8100/api/sources/1/crawl
```

## 项目结构

```
intel-hub/
├── main.py                  # FastAPI 入口
├── config.py                # 配置（数据库、关键词、阈值）
├── database.py              # DB 连接
├── models.py                # SQLAlchemy 模型
├── schema.sql               # 建库 SQL + 种子数据
├── scheduler.py             # 定时采集调度
├── requirements.txt
├── collectors/              # 采集器
│   ├── base.py              #   基类
│   ├── rss_collector.py     #   RSS 采集器
│   ├── web_collector.py     #   HTML 爬虫
│   └── wechat_collector.py  #   搜狗微信采集器
├── analyzers/               # 分析引擎
│   ├── keyword_matcher.py   #   品牌关键词匹配
│   └── rule_engine.py       #   规则评分引擎 (P0-P3)
├── routers/                 # API 路由
│   ├── sources.py           #   信源管理
│   ├── articles.py          #   文章/情报流
│   └── alerts.py            #   预警管理 + 外部接口
└── web/                     # 前端
    ├── index.html           #   Kanban 看板
    ├── css/style.css
    └── js/
        ├── api-base.js
        └── app.js
```

## API 速查

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/sources` | 信源列表 |
| POST | `/api/sources/{id}/crawl` | 手动触发采集 |
| GET | `/api/articles?brand_id=&keyword=` | 文章列表 |
| GET | `/api/articles/{id}` | 文章详情 |
| GET | `/api/feed` | 实时情报流 |
| GET | `/api/alerts?priority=P0&status=pending` | 预警列表 |
| GET | `/api/alerts/stats` | 统计卡数据 |
| PUT | `/api/alerts/{id}/status?status=confirmed` | 更新预警状态 |
| GET | `/api/alerts/external?brand_id=1` | 供沙盘 Tab3 调用 |
| GET | `/api/sources/status` | 信源健康状态 |
| GET | `/api/health` | 健康检查 |

## 故障速查

| 症状 | 处理 |
|------|------|
| MySQL 连接失败 | 确认 3306 端口，改 config.py 中的 DB_HOST/DB_PASSWORD |
| RSS 拉不到 | 检查网络，部分 RSS 需科学上网 |
| 搜狗微信返回空 | 触发验证码，等 30 分钟后再试 |
| 依赖装不上 | 用 Python 3.10-3.12，不要用 3.13+ |
