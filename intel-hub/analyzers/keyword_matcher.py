"""外部情报平台 — 品牌关键词匹配器"""

import re
from typing import List, Tuple

from config import BRAND_KEYWORDS


class KeywordMatcher:
    """在文本中匹配品牌关键词"""

    def __init__(self, brand_config: dict = None):
        self.brands = brand_config or BRAND_KEYWORDS

    def match(self, text: str) -> List[dict]:
        """
        在 text 中查找品牌匹配。
        返回: [{"brand_id": 1, "brand_name": "美的", "keyword": "美的", "relevance": 1.0}, ...]
        """
        if not text:
            return []

        results = []
        seen_brands = set()

        for key, brand in self.brands.items():
            for kw in brand["keywords"]:
                if self._match_keyword(text, kw):
                    if brand["brand_id"] not in seen_brands:
                        # 精确匹配权重最高
                        relevance = 1.0 if kw in brand["keywords"][:3] else 0.7
                        results.append({
                            "brand_id": brand["brand_id"],
                            "brand_name": brand["name"],
                            "keyword": kw,
                            "relevance": relevance,
                        })
                        seen_brands.add(brand["brand_id"])

        return results

    @staticmethod
    def _match_keyword(text: str, keyword: str) -> bool:
        """检查 keyword 是否在 text 中出现（忽略大小写）"""
        return keyword.lower() in text.lower()
