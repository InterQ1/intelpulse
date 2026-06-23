-- 外部情报平台 · 数据库初始化脚本
-- 用法：mysql -u root < schema.sql

CREATE DATABASE IF NOT EXISTS intel_hub_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE intel_hub_db;

-- 信源注册表
CREATE TABLE IF NOT EXISTS intel_sources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(64) NOT NULL COMMENT '信源名称',
    type ENUM('rss','web','wechat','api','manual','sogou_news') NOT NULL,
    url VARCHAR(512),
    crawl_interval INT DEFAULT 900 COMMENT '抓取间隔(秒)',
    source_weight VARCHAR(16) DEFAULT 'industry' COMMENT '信源权重等级',
    is_active TINYINT(1) DEFAULT 1,
    last_crawl_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 原始情报文章
CREATE TABLE IF NOT EXISTS intel_articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_id INT NOT NULL,
    url VARCHAR(1024) NOT NULL,
    url_hash CHAR(32) NOT NULL COMMENT 'MD5(url) 精确去重',
    title VARCHAR(512) NOT NULL,
    raw_html TEXT,
    clean_text TEXT COMMENT '清洗后的纯文本',
    published_at DATETIME,
    crawled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    fingerprint CHAR(64) COMMENT 'simhash 语义去重',
    status ENUM('new','deduped','analyzed','archived') DEFAULT 'new',
    UNIQUE KEY uk_url_hash (url_hash),
    INDEX idx_source (source_id),
    INDEX idx_published (published_at),
    INDEX idx_status (status),
    FOREIGN KEY (source_id) REFERENCES intel_sources(id)
) ENGINE=InnoDB;

-- 品牌关键词映射
CREATE TABLE IF NOT EXISTS intel_brand_keywords (
    id INT AUTO_INCREMENT PRIMARY KEY,
    brand_id INT NOT NULL COMMENT '对应品牌 ID',
    keyword VARCHAR(128) NOT NULL,
    match_type ENUM('exact','fuzzy','product') DEFAULT 'fuzzy',
    weight INT DEFAULT 1
) ENGINE=InnoDB;

-- 文章-品牌关联
CREATE TABLE IF NOT EXISTS intel_article_brands (
    id INT AUTO_INCREMENT PRIMARY KEY,
    article_id INT NOT NULL,
    brand_id INT NOT NULL,
    match_keyword VARCHAR(128),
    relevance_score DECIMAL(3,2),
    UNIQUE KEY uk_article_brand (article_id, brand_id),
    FOREIGN KEY (article_id) REFERENCES intel_articles(id)
) ENGINE=InnoDB;

-- 分析结果/预警
CREATE TABLE IF NOT EXISTS intel_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    article_id INT NOT NULL,
    brand_id INT COMMENT '可为 NULL（行业级别预警）',
    title VARCHAR(256) NOT NULL,
    summary TEXT,
    category ENUM('风险预警','增长机会','行业动态','竞品动作','政策法规') NOT NULL DEFAULT '行业动态',
    priority ENUM('P0','P1','P2','P3') NOT NULL DEFAULT 'P3',
    sentiment ENUM('negative','neutral','positive') NOT NULL,
    keywords JSON COMMENT '触发关键词列表',
    alert_reason VARCHAR(256),
    score INT DEFAULT 0 COMMENT '综合评分 0-100',
    status ENUM('pending','confirmed','closed','snoozed') DEFAULT 'pending',
    assigned_to VARCHAR(64),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    closed_at DATETIME,
    FOREIGN KEY (article_id) REFERENCES intel_articles(id),
    INDEX idx_brand_priority (brand_id, priority),
    INDEX idx_status (status),
    INDEX idx_created (created_at)
) ENGINE=InnoDB;

-- 采集日志
CREATE TABLE IF NOT EXISTS intel_crawl_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_id INT NOT NULL,
    started_at DATETIME,
    finished_at DATETIME,
    articles_found INT DEFAULT 0,
    articles_new INT DEFAULT 0,
    status ENUM('success','partial','failed') NOT NULL,
    error_message TEXT,
    FOREIGN KEY (source_id) REFERENCES intel_sources(id)
) ENGINE=InnoDB;

-- 种子数据：11 个信源（3 RSS + 1 行业站 + 1 微信 + 6 搜狗新闻）
INSERT INTO intel_sources (name, type, url, crawl_interval, source_weight) VALUES
  ('36氪', 'rss', 'https://36kr.com/feed', 900, 'tier1'),
  ('虎嗅', 'rss', 'https://www.huxiu.com/rss/0.xml', 900, 'tier1'),
  ('新浪科技', 'rss', 'https://tech.sina.com.cn/rss/index.xml', 900, 'tier1'),
  ('家电圈', 'web', 'https://www.jdqu.com/', 1800, 'industry'),
  ('搜狗微信-美的', 'wechat', 'https://weixin.sogou.com/weixin?type=2&query=美的集团', 3600, 'wechat'),
  ('搜狗新闻-美的',   'sogou_news', 'https://news.sogou.com/news?query=美的集团',   1800, 'industry'),
  ('搜狗新闻-九阳',   'sogou_news', 'https://news.sogou.com/news?query=九阳股份',   1800, 'industry'),
  ('搜狗新闻-苏泊尔', 'sogou_news', 'https://news.sogou.com/news?query=苏泊尔电器', 1800, 'industry'),
  ('搜狗新闻-小熊',   'sogou_news', 'https://news.sogou.com/news?query=小熊电器',   1800, 'industry'),
  ('搜狗新闻-摩菲',   'sogou_news', 'https://news.sogou.com/news?query=摩飞电器',   1800, 'industry'),
  ('搜狗新闻-家电',   'sogou_news', 'https://news.sogou.com/news?query=家电行业',   1800, 'industry');

-- 种子品牌关键词（5 品牌）
INSERT INTO intel_brand_keywords (brand_id, keyword, match_type, weight) VALUES
  (1, '美的', 'exact', 3), (1, '美的集团', 'fuzzy', 2), (1, 'COLMO', 'exact', 2), (1, '小天鹅', 'exact', 2),
  (2, '九阳', 'exact', 3), (2, '九阳股份', 'fuzzy', 2), (2, 'SharkNinja', 'exact', 2),
  (3, '苏泊尔', 'exact', 3), (3, '苏泊尔电器', 'fuzzy', 2), (3, 'SEB', 'exact', 2),
  (4, '小熊电器', 'exact', 3), (4, '小熊', 'fuzzy', 2),
  (5, '摩菲', 'exact', 3), (5, '摩飞', 'exact', 3), (5, 'Morphy', 'exact', 2);
