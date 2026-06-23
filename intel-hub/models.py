"""外部情报平台 — SQLAlchemy 模型"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float, JSON,
    Enum as SAEnum, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from database import Base


class IntelSource(Base):
    """信源注册表"""
    __tablename__ = "intel_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), nullable=False, comment="信源名称")
    type = Column(SAEnum("rss", "web", "wechat", "api", "manual"), nullable=False)
    url = Column(String(512))
    crawl_interval = Column(Integer, default=900, comment="抓取间隔(秒)")
    source_weight = Column(String(16), default="industry", comment="official/tier1/industry/wechat/forum")
    is_active = Column(Integer, default=1)
    last_crawl_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)


class IntelArticle(Base):
    """原始情报文章"""
    __tablename__ = "intel_articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey("intel_sources.id"), nullable=False)
    url = Column(String(1024), nullable=False)
    url_hash = Column(String(32), nullable=False, comment="MD5(url) 精确去重")
    title = Column(String(512), nullable=False)
    raw_html = Column(Text)
    clean_text = Column(Text, comment="清洗后的纯文本")
    published_at = Column(DateTime)
    crawled_at = Column(DateTime, default=datetime.now)
    fingerprint = Column(String(64), comment="simhash 语义去重")
    status = Column(SAEnum("new", "deduped", "analyzed", "archived"), default="new")

    source = relationship("IntelSource", lazy="joined")
    article_brands = relationship("IntelArticleBrand", lazy="joined")

    __table_args__ = (
        UniqueConstraint("url_hash", name="uk_url_hash"),
        Index("idx_source", "source_id"),
        Index("idx_published", "published_at"),
        Index("idx_status", "status"),
    )


class IntelBrandKeyword(Base):
    """品牌-关键词映射"""
    __tablename__ = "intel_brand_keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brand_id = Column(Integer, nullable=False, comment="对应品牌 ID")
    keyword = Column(String(128), nullable=False)
    match_type = Column(SAEnum("exact", "fuzzy", "product"), default="fuzzy")
    weight = Column(Integer, default=1)


class IntelArticleBrand(Base):
    """文章-品牌关联"""
    __tablename__ = "intel_article_brands"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("intel_articles.id"), nullable=False)
    brand_id = Column(Integer, nullable=False)
    match_keyword = Column(String(128))
    relevance_score = Column(Float)

    __table_args__ = (
        UniqueConstraint("article_id", "brand_id", name="uk_article_brand"),
    )


class IntelAlert(Base):
    """分析结果 / 预警"""
    __tablename__ = "intel_alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("intel_articles.id"), nullable=False)
    brand_id = Column(Integer, comment="可为 NULL（行业级别）")
    title = Column(String(256), nullable=False)
    summary = Column(Text)
    category = Column(
        SAEnum("风险预警", "增长机会", "行业动态", "竞品动作", "政策法规"),
        nullable=False, default="行业动态"
    )
    priority = Column(SAEnum("P0", "P1", "P2", "P3"), nullable=False, default="P3")
    sentiment = Column(SAEnum("negative", "neutral", "positive"), nullable=False)
    keywords = Column(JSON, comment="触发关键词")
    alert_reason = Column(String(256))
    score = Column(Integer, default=0, comment="综合评分")
    status = Column(SAEnum("pending", "confirmed", "closed", "snoozed"), default="pending")
    assigned_to = Column(String(64))
    created_at = Column(DateTime, default=datetime.now)
    closed_at = Column(DateTime)

    article = relationship("IntelArticle", lazy="joined")

    __table_args__ = (
        Index("idx_brand_priority", "brand_id", "priority"),
        Index("idx_status", "status"),
        Index("idx_created", "created_at"),
    )


class IntelCrawlLog(Base):
    """采集日志"""
    __tablename__ = "intel_crawl_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey("intel_sources.id"), nullable=False)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    articles_found = Column(Integer, default=0)
    articles_new = Column(Integer, default=0)
    status = Column(SAEnum("success", "partial", "failed"), nullable=False)
    error_message = Column(Text)
