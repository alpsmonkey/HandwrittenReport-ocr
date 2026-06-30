"""
OCR Abstract Base Class
=======================
OCR API: All third-party OCR services implement this interface.

To add a new OCR provider:
1. Create a new file in src/ocr/ (e.g. my_provider.py)
2. Inherit from BaseOCRProvider
3. Implement the recognize() method
4. Register it in src/ocr/__init__.py PROVIDER_REGISTRY
5. Add config entry in config/ocr_config.yaml
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any, List


@dataclass
class OCRResult:
    """Standardized OCR result returned by all providers."""
    text: str
    confidence: float = 0.0
    raw_response: Dict[str, Any] = field(default_factory=dict)
    provider: str = ""
    image_path: str = ""
    success: bool = True
    error: str = ""

    @property
    def word_count(self) -> int:
        return len(self.text.split()) if self.text else 0


@dataclass
class OCRConfig:
    """Configuration for an OCR provider instance."""
    provider_name: str
    api_key: str = ""
    api_secret: str = ""
    endpoint: str = ""
    language: str = "zh-CN"
    options: Dict[str, Any] = field(default_factory=dict)


class BaseOCRProvider(ABC):
    """
    Abstract OCR Provider Interface.
    
    Every third-party OCR service must inherit this class and implement recognize().
    This ensures the orchestrator can swap providers without changing workflow code.
    """

    def __init__(self, config: OCRConfig):
        self.config = config
        self.name = config.provider_name

    @abstractmethod
    def recognize(self, image_path: str | Path) -> OCRResult:
        """
        Recognize text from a single image.
        
        Args:
            image_path: Path to the image file (jpg, png, tiff, bmp, pdf).
            
        Returns:
            OCRResult with extracted text and metadata.
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        Verify the provider is properly configured and reachable.
        
        Returns:
            True if the provider is ready to accept requests.
        """
        pass

    def recognize_batch(self, image_paths: List[str | Path]) -> List[OCRResult]:
        """
        Recognize text from multiple images. 
        Default implementation calls recognize() sequentially.
        Override for concurrent/parallel processing.
        """
        results = []
        for path in image_paths:
            results.append(self.recognize(path))
        return results

    def __repr__(self):
        return f"<{self.__class__.__name__} provider={self.name}>"
