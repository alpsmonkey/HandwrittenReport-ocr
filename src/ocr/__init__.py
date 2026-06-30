"""
OCR Provider Registry & Factory
================================
Central entry point for creating OCR provider instances.
"""

from .base import BaseOCRProvider, OCRConfig, OCRResult
from .local_provider import LocalOCRProvider
from .tencent_provider import TencentOCRProvider
from .baidu_provider import BaiduOCRProvider
from .custom_http_provider import CustomHTTPProvider
from .mock_provider import MockOCRProvider

PROVIDER_REGISTRY = {
    "local": LocalOCRProvider,
    "tencent": TencentOCRProvider,
    "baidu": BaiduOCRProvider,
    "custom_http": CustomHTTPProvider,
    "mock": MockOCRProvider,
}

PROVIDER_CATEGORIES = {
    "local": "local",
    "tencent": "api",
    "baidu": "api",
    "custom_http": "api",
    "mock": "local",
}


def create_provider(config: OCRConfig) -> BaseOCRProvider:
    """
    Create an OCR provider instance from config.
    
    Args:
        config: OCRConfig with provider_name and credentials.
        
    Returns:
        Configured OCR provider instance.
        
    Raises:
        ValueError: If provider_name is not registered.
    """
    provider_class = PROVIDER_REGISTRY.get(config.provider_name)
    if provider_class is None:
        raise ValueError(
            f"Unknown OCR provider: '{config.provider_name}'. "
            f"Available: {list(PROVIDER_REGISTRY.keys())}"
        )
    return provider_class(config)


def list_providers() -> list:
    """List all registered provider names."""
    return list(PROVIDER_REGISTRY.keys())


__all__ = [
    "BaseOCRProvider",
    "OCRConfig",
    "OCRResult",
    "PROVIDER_REGISTRY",
    "PROVIDER_CATEGORIES",
    "create_provider",
    "list_providers",
]
