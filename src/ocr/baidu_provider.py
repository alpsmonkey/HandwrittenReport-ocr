"""
Baidu Cloud OCR Provider
========================
Uses Baidu Cloud Handwriting OCR API.

Prerequisites:
    pip install requests

Config (config/ocr_config.yaml):
    provider: baidu
    api_key: "your-api-key"
    api_secret: "your-secret-key"
    endpoint: "https://aip.baidubce.com"
    options:
        token_url: "https://aip.baidubce.com/oauth/2.0/token"
        ocr_url: "https://aip.baidubce.com/rest/2.0/ocr/v1/handwriting"
"""

import base64
import time
from pathlib import Path
from typing import Any, Dict

from .base import BaseOCRProvider, OCRConfig, OCRResult


class BaiduOCRProvider(BaseOCRProvider):
    """Baidu Cloud Handwriting OCR (手写文字识别)."""

    def __init__(self, config: OCRConfig):
        super().__init__(config)
        self._access_token = None
        self._token_expires = 0

    def _get_token(self) -> str:
        if self._access_token and time.time() < self._token_expires:
            return self._access_token

        import requests

        token_url = self.config.options.get(
            "token_url",
            "https://aip.baidubce.com/oauth/2.0/token",
        )
        resp = requests.post(
            token_url,
            params={
                "grant_type": "client_credentials",
                "client_id": self.config.api_key,
                "client_secret": self.config.api_secret,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        self._token_expires = time.time() + data.get("expires_in", 2592000) - 300
        return self._access_token

    def recognize(self, image_path: str | Path) -> OCRResult:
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
            import requests

            token = self._get_token()
            ocr_url = self.config.options.get(
                "ocr_url",
                "https://aip.baidubce.com/rest/2.0/ocr/v1/handwriting",
            )

            with open(image_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode("utf-8")

            resp = requests.post(
                ocr_url,
                params={"access_token": token},
                data={"image": image_data},
            )
            resp.raise_for_status()
            data = resp.json()

            if "error_code" in data:
                return OCRResult(
                    text="",
                    success=False,
                    error=f"{data.get('error_code')}: {data.get('error_msg')}",
                    raw_response=data,
                    provider=self.name,
                    image_path=str(image_path),
                )

            text_parts = []
            for item in data.get("words_result", []):
                text_parts.append(item.get("words", ""))

            full_text = "\n".join(text_parts)

            return OCRResult(
                text=full_text,
                confidence=data.get("log_id", 0),
                raw_response=data,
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
            self._get_token()
            return True
        except Exception:
            return False
