"""外部情报平台 — 规则评分引擎"""

import re
from datetime import datetime, timedelta
from typing import List, Optional

from config import (
    RISK_KEYWORDS, COMPETITOR_KEYWORDS, POLICY_KEYWORDS,
    ALERT_THRESHOLDS, SOURCE_WEIGHTS,
)


class RuleEngine:
    """
    规则引擎：对文章打分 + 分类 + 定级。

    最终分数 = 信源权重 × (关键词命中分 + 情感分 + 时效分 + 频次分)
    """

    def __init__(self):
        self.risk_kw = RISK_KEYWORDS
        self.competitor_kw = COMPETITOR_KEYWORDS
        self.policy_kw = POLICY_KEYWORDS

    def evaluate(self, article: dict, brand_matches: List[dict],
                 duplicate_count: int = 0) -> dict:
        """
        article: 文章 dict，需含 title, clean_text, published_at, source_weight
        brand_matches: KeywordMatcher 返回的匹配列表
        duplicate_count: 同一事件被多少个信源报道

        返回 alert dict，含 score, priority, category, sentiment, keywords, alert_reason
        """
        text = f"{article.get('title', '')} {article.get('clean_text', '')}"
        source_weight = SOURCE_WEIGHTS.get(
            article.get("source_weight", "industry"), 1.0
        )

        # ---- 1. 关键词命中分 ----
        kw_score = 0
        matched_kw = []
        sentiment_hits = {"negative": 0, "neutral": 0}

        for kw, pts in self.risk_kw.items():
            if kw in text:
                kw_score += pts
                matched_kw.append(kw)
                sentiment_hits["negative"] += 1

        for kw, pts in self.competitor_kw.items():
            if kw in text:
                kw_score += pts
                matched_kw.append(kw)

        for kw, pts in self.policy_kw.items():
            if kw in text:
                kw_score += pts
                matched_kw.append(kw)

        # ---- 2. 情感分 ----
        if sentiment_hits["negative"] > 0:
            sentiment_score = 20
            sentiment = "negative"
        elif kw_score > 15:
            sentiment_score = 5
            sentiment = "neutral"
        else:
            sentiment_score = 0
            sentiment = "positive"

        # ---- 3. 时效分 ----
        freshness_score = self._calc_freshness(article.get("published_at"))

        # ---- 4. 频次分 ----
        if duplicate_count >= 3:
            frequency_score = 20
        elif duplicate_count >= 2:
            frequency_score = 10
        else:
            frequency_score = 0

        # ---- 综合 ----
        raw_score = kw_score + sentiment_score + freshness_score + frequency_score
        final_score = int(raw_score * source_weight)

        # ---- 分级 ----
        if final_score >= ALERT_THRESHOLDS["P0"]:
            priority = "P0"
        elif final_score >= ALERT_THRESHOLDS["P1"]:
            priority = "P1"
        elif final_score >= ALERT_THRESHOLDS["P2"]:
            priority = "P2"
        else:
            priority = "P3"

        # ---- 分类 ----
        category = self._classify(matched_kw, sentiment)

        # ---- 预警原因 ----
        alert_reason = self._build_reason(
            matched_kw, sentiment, final_score, duplicate_count
        )

        return {
            "score": final_score,
            "priority": priority,
            "category": category,
            "sentiment": sentiment,
            "keywords": matched_kw[:10],
            "alert_reason": alert_reason,
        }

    @staticmethod
    def _calc_freshness(published_at) -> int:
        """计算时效分：<1h=15, <6h=10, <24h=5, 否则 0"""
        if not published_at:
            return 5
        now = datetime.now()
        delta = now - published_at
        if delta < timedelta(hours=1):
            return 15
        elif delta < timedelta(hours=6):
            return 10
        elif delta < timedelta(hours=24):
            return 5
        return 0

    @staticmethod
    def _classify(matched_kw: List[str], sentiment: str) -> str:
        """根据关键词和情感分类"""
        risk_count = sum(1 for kw in matched_kw if kw in RISK_KEYWORDS)
        policy_count = sum(1 for kw in matched_kw if kw in POLICY_KEYWORDS)
        competitor_count = sum(1 for kw in matched_kw if kw in COMPETITOR_KEYWORDS)

        if risk_count > 0 and sentiment == "negative":
            return "风险预警"
        elif policy_count > risk_count:
            return "政策法规"
        elif competitor_count > 0:
            return "竞品动作"
        elif sentiment == "positive":
            return "增长机会"
        return "行业动态"

    @staticmethod
    def _build_reason(kw: List[str], sentiment: str, score: int,
                      dup_count: int) -> str:
        """生成预警原因文案"""
        parts = []
        if kw:
            parts.append(f"命中关键词: {', '.join(kw[:5])}")
        parts.append(f"情感: {sentiment}")
        parts.append(f"评分: {score}")
        if dup_count >= 2:
            parts.append(f"多信源({dup_count})报道")
        return "；".join(parts)
