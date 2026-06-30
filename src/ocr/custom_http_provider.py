"""
Custom HTTP OCR Provider
========================
Connects to any third-party OCR service via HTTP API.
This is the primary extension point for plugging in custom OCR services.

Config (config/ocr_config.yaml):
    provider: custom_http
    api_key: "your-api-key"
    endpoint: "https://your-ocr-service.com/api/recognize"
    options:
        method: "POST"
        image_field: "image"           # form field name for image data
        auth_header: "Authorization"    # header name for auth
        auth_prefix: "Bearer "          # prefix for auth value
        response_text_path: "data.text" # dot-notation path to text in JSON response
        response_confidence_path: "data.confidence"
        base64_encode: true             # base64 encode image or send as multipart
"""

import base64
from pathlib import Path
from typing import Any, Dict

from .base import BaseOCRProvider, OCRConfig, OCRResult


def _get_nested(data: dict, path: str, default=None):
    """Get value from nested dict using dot-notation path."""
    keys = path.split(".")
    for key in keys:
        if isinstance(data, dict):
            data = data.get(key, default)
        else:
            return default
    return data


class CustomHTTPProvider(BaseOCRProvider):
    """
    Generic HTTP OCR provider.
    
    Supports any OCR service that accepts an image via HTTP POST and returns JSON.
    All request/response mapping is configurable via options.
    """

    def __init__(self, config: OCRConfig):
        super().__init__(config)
        self._opts = config.options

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

            with open(image_path, "rb") as f:
                image_bytes = f.read()

            method = self._opts.get("method", "POST").upper()
            base64_encode = self._opts.get("base64_encode", True)
            image_field = self._opts.get("image_field", "image")

            headers = {}
            auth_header = self._opts.get("auth_header", "")
            auth_prefix = self._opts.get("auth_prefix", "Bearer ")
            if auth_header and self.config.api_key:
                headers[auth_header] = f"{auth_prefix}{self.config.api_key}"

            url = self.config.endpoint

            if base64_encode:
                image_data = base64.b64encode(image_bytes).decode("utf-8")
                payload = {image_field: image_data}
                resp = requests.request(method, url, json=payload, headers=headers, timeout=60)
            else:
                files = {image_field: (image_path.name, image_bytes)}
                resp = requests.request(method, url, files=files, headers=headers, timeout=60)

            resp.raise_for_status()
            data = resp.json()

            text_path = self._opts.get("response_text_path", "text")
            confidence_path = self._opts.get("response_confidence_path", "confidence")

            text = _get_nested(data, text_path, "")
            confidence = _get_nested(data, confidence_path, 0.0)

            return OCRResult(
                text=text,
                confidence=float(confidence) if confidence else 0.0,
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
            import requests

            url = self.config.endpoint
            resp = requests.head(url, timeout=10)
            return resp.status_code < 500
        except Exception:
            return False
