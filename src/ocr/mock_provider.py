"""
Mock OCR Provider
=================
For testing without real API keys. Returns placeholder text.
"""

from pathlib import Path
import hashlib

from .base import BaseOCRProvider, OCRConfig, OCRResult


class MockOCRProvider(BaseOCRProvider):
    """Mock provider for development/testing. Generates deterministic fake OCR text."""

    SAMPLE_TEXTS = [
        "2024年第三季度成本分析报告\n\n本月标准成本偏差分析：\n1. 材料成本差异 +12.3%\n2. 人工成本差异 -3.5%\n3. 制造费用差异 +8.1%\n\n备注：注塑车间原材料价格波动较大，建议采购部关注。",
        "生产订单结算月报\n\n订单号: 80001234\n产品: 精密模具-A型\n标准成本: 125,000元\n实际成本: 138,500元\n差异: +13,500元 (+10.8%)\n\n原因分析：BOM层级材料替换导致成本上升。",
        "费用异常监控报告\n\n期间: 2024年9月\n异常项: 差旅费同比+45%\n根因: 项目验收集中出差\n建议: 建立月度出差预算管控机制",
    ]

    def recognize(self, image_path: str | Path) -> OCRResult:
        image_path = Path(image_path)
        # Deterministic text selection based on filename hash
        hash_val = int(hashlib.md5(str(image_path).encode()).hexdigest(), 16)
        text = self.SAMPLE_TEXTS[hash_val % len(self.SAMPLE_TEXTS)]

        return OCRResult(
            text=text,
            confidence=0.95,
            raw_response={"mock": True},
            provider=self.name,
            image_path=str(image_path),
            success=True,
        )

    def health_check(self) -> bool:
        return True
