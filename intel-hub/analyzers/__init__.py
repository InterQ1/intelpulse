"""外部情报平台 — 分析管道（串联匹配 + 评分）"""

from .keyword_matcher import KeywordMatcher
from .rule_engine import RuleEngine

_matcher = KeywordMatcher()
_engine = RuleEngine()


def analyze_article(article: dict, duplicate_count: int = 0) -> dict:
    """
    对一篇文章执行完整分析管道：
      1. 品牌关键词匹配
      2. 规则引擎评分

    返回:
      {
        "brand_matches": [...],
        "alert": {...},         # 评分结果；分数 < P2 阈值时可忽略
      }
    """
    text = f"{article.get('title', '')} {article.get('clean_text', '')}"
    brand_matches = _matcher.match(text)
    alert = _engine.evaluate(article, brand_matches, duplicate_count)
    return {
        "brand_matches": brand_matches,
        "alert": alert,
    }
