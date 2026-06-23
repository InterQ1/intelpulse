"""外部情报平台 — 采集器工厂"""

from .rss_collector import RSSCollector
from .web_collector import WebCollector
from .wechat_collector import WechatCollector
from .sogou_news_collector import SogouNewsCollector
from .ebrun_collector import EbrunCollector
from .html_list_collector import HtmlListCollector

# 按 type 字段映射
COLLECTOR_MAP = {
    "rss": RSSCollector,
    "web": WebCollector,
    "wechat": WechatCollector,
    "sogou_news": SogouNewsCollector,
    "ebrun": EbrunCollector,
    "html_list": HtmlListCollector,
}


def create_collector(source_record: dict):
    """根据信源类型创建对应的采集器实例"""
    source_type = source_record.get("type", "rss")
    cls = COLLECTOR_MAP.get(source_type)
    if cls is None:
        raise ValueError(f"未知的采集器类型: {source_type}，支持: {list(COLLECTOR_MAP)}")
    return cls(source_record)


def create_collector(source_record: dict):
    """根据信源类型创建对应的采集器实例"""
    source_type = source_record.get("type", "rss")
    cls = COLLECTOR_MAP.get(source_type)
    if cls is None:
        raise ValueError(f"未知的采集器类型: {source_type}，支持: {list(COLLECTOR_MAP)}")
    return cls(source_record)
