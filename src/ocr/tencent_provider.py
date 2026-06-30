"""
Tencent Cloud OCR Provider
==========================
Uses Tencent Cloud General Handwriting OCR API.

Prerequisites:
    pip install tencentcloud-sdk-python

Config (config/ocr_config.yaml):
    provider: tencent
    api_key: "your-secret-id"
    api_secret: "your-secret-key"
    endpoint: "ocr.tencentcloudapi.com"
    options:
        region: "ap-guangzhou"
"""

from pathlib import Path
from typing import Any, Dict

from .base import BaseOCRProvider, OCRConfig, OCRResult


class TencentOCRProvider(BaseOCRProvider):
    """Tencent Cloud General Handwriting OCR (通用印刷体/手写体识别)."""

    def __init__(self, config: OCRConfig):
        super().__init__(config)
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            from tencentcloud.common import credential
            from tencentcloud.common.profile.client_profile import ClientProfile
            from tencentcloud.common.profile.http_profile import HttpProfile
            from tencentcloud.ocr.v20181119 import ocr_client

            cred = credential.Credential(
                self.config.api_key,
                self.config.api_secret,
            )
            http_profile = HttpProfile()
            http_profile.endpoint = self.config.endpoint or "ocr.tencentcloudapi.com"
            client_profile = ClientProfile()
            client_profile.httpProfile = http_profile
            region = self.config.options.get("region", "ap-guangzhou")
            self._client = ocr_client.OcrClient(cred, region, client_profile)
            return self._client
        except ImportError:
            raise ImportError(
                "tencentcloud-sdk-python not installed. "
                "Run: pip install tencentcloud-sdk-python"
            )

    def recognize(self, image_path: str | Path) -> OCRResult:
        import base64

        image_path = Path(image_path)
        if not image_path.exists():
            return OCRResult(
                text="",
                success=False,
                error=f"Image not found: {image_path}",
                provider=self.name,
                image_path=str(image_path),
            )

        try:
            from tencentcloud.ocr.v20181119 import models

            client = self._get_client()

            with open(image_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode("utf-8")

            req = models.GeneralHandwritingOCRRequest()
            req.ImageBase64 = image_data

            resp = client.GeneralHandwritingOCR(req)

            text_parts = []
            for item in resp.TextDetections:
                text_parts.append(item.DetectedText)

            full_text = "\n".join(text_parts)

            return OCRResult(
                text=full_text,
                confidence=getattr(resp, "Confidence", 0.0),
                raw_response=resp._serialize() if hasattr(resp, "_serialize") else {},
                provider=self.name,
                image_path=str(image_path),
                success=True,
            )
        except Exception as e:
            return OCRResult(
                text="",
                success=False,
                error=str(e),
                provider=self.name,
                image_path=str(image_path),
            )

    def health_check(self) -> bool:
        try:
            self._get_client()
            return True
        except Exception:
            return False
