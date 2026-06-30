"""
Local OCR Provider (Tesseract)
================================
Uses Tesseract OCR engine running locally. No API key needed.

Prerequisites:
    1. Install Tesseract OCR engine:
       Windows:  Download from https://github.com/UB-Mannheim/tesseract/wiki
                 Default path: C:\\Program Files\\Tesseract-OCR\\tesseract.exe
       macOS:    brew install tesseract tesseract-lang
       Linux:    sudo apt install tesseract-ocr tesseract-ocr-chi-sim

    2. Install Python bindings:
       pip install pytesseract Pillow

Config (config/ocr_config.yaml):
    provider: local
    options:
        tesseract_cmd: "C:/Program Files/Tesseract-OCR/tesseract.exe"  # Windows
        lang: "chi_sim+eng"    # Chinese simplified + English
        config: "--psm 6"      # Page segmentation mode
"""

from pathlib import Path
from typing import Any, Dict

from .base import BaseOCRProvider, OCRConfig, OCRResult


class LocalOCRProvider(BaseOCRProvider):
    """Local Tesseract OCR provider. Runs entirely on-device, no network needed."""

    def __init__(self, config: OCRConfig):
        super().__init__(config)
        self._opts = config.options
        self._tesseract_cmd = self._opts.get(
            "tesseract_cmd",
            "tesseract",  # Fallback to PATH
        )
        self._lang = self._opts.get("lang", "chi_sim+eng")
        self._psm = self._opts.get("config", "--psm 6")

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
            import pytesseract
            from PIL import Image

            # Set tesseract executable path if specified
            if self._tesseract_cmd and self._tesseract_cmd != "tesseract":
                pytesseract.pytesseract.tesseract_cmd = self._tesseract_cmd

            # Handle PDF files: convert first page to image
            if image_path.suffix.lower() == ".pdf":
                return self._recognize_pdf(image_path)

            img = Image.open(image_path)

            # Convert to RGB if necessary (for CMYK or other modes)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")

            text = pytesseract.image_to_string(
                img,
                lang=self._lang,
                config=self._psm,
            )

            # Get confidence data
            try:
                data = pytesseract.image_to_data(
                    img,
                    lang=self._lang,
                    config=self._psm,
                    output_type=pytesseract.Output.DICT,
                )
                confidences = [
                    int(c) for c in data.get("conf", [])
                    if str(c).lstrip("-").isdigit() and int(c) > 0
                ]
                avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
            except Exception:
                avg_conf = 0.0

            return OCRResult(
                text=text.strip(),
                confidence=avg_conf,
                raw_response={"lang": self._lang, "psm": self._psm},
                provider=self.name,
                image_path=str(image_path),
                success=True,
            )
        except ImportError:
            return OCRResult(
                text="",
                success=False,
                error="pytesseract or Pillow not installed. Run: pip install pytesseract Pillow",
                provider=self.name,
                image_path=str(image_path),
            )
        except Exception as e:
            error_msg = str(e)
            if "tesseract is not installed" in error_msg.lower() or "not found" in error_msg.lower():
                error_msg = (
                    "Tesseract engine not found. Install from: "
                    "https://github.com/UB-Mannheim/tesseract/wiki "
                    "Then set 'tesseract_cmd' in config/ocr_config.yaml"
                )
            return OCRResult(
                text="",
                success=False,
                error=error_msg,
                provider=self.name,
                image_path=str(image_path),
            )

    def _recognize_pdf(self, pdf_path: Path) -> OCRResult:
        """Convert PDF first page to image, then OCR."""
        try:
            import fitz  # PyMuPDF
        except ImportError:
            try:
                from pdf2image import convert_from_path
                images = convert_from_path(str(pdf_path), first_page=1, last_page=1)
                if not images:
                    return OCRResult(
                        text="",
                        success=False,
                        error="Could not convert PDF to image",
                        provider=self.name,
                        image_path=str(pdf_path),
                    )
                import pytesseract
                text = pytesseract.image_to_string(
                    images[0], lang=self._lang, config=self._psm
                )
                return OCRResult(
                    text=text.strip(),
                    confidence=0.0,
                    provider=self.name,
                    image_path=str(pdf_path),
                    success=True,
                )
            except ImportError:
                return OCRResult(
                    text="",
                    success=False,
                    error="PDF support requires PyMuPDF or pdf2image. Run: pip install PyMuPDF",
                    provider=self.name,
                    image_path=str(pdf_path),
                )

        doc = fitz.open(str(pdf_path))
        page = doc[0]
        pix = page.get_pixmap(dpi=300)
        import io
        from PIL import Image
        import pytesseract

        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img, lang=self._lang, config=self._psm)

        doc.close()
        return OCRResult(
            text=text.strip(),
            confidence=0.0,
            provider=self.name,
            image_path=str(pdf_path),
            success=True,
        )

    def health_check(self) -> bool:
        try:
            import pytesseract

            if self._tesseract_cmd and self._tesseract_cmd != "tesseract":
                pytesseract.pytesseract.tesseract_cmd = self._tesseract_cmd

            version = pytesseract.get_tesseract_version()
            return version is not None
        except Exception:
            return False
