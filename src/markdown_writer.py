"""
Markdown Writer
================
Converts OCR results into structured Markdown files.
Each handwritten report produces one .md file.
"""

from pathlib import Path
from datetime import datetime
from typing import Optional

from src.ocr.base import OCRResult


def generate_markdown(
    result: OCRResult,
    output_dir: str | Path,
    index: int = 0,
) -> Path:
    """
    Generate a Markdown file from an OCR result.
    
    Args:
        result: OCR recognition result.
        output_dir: Directory to write the .md file.
        index: File index for naming (0-based).
        
    Returns:
        Path to the generated .md file.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    image_name = Path(result.image_path).stem
    md_filename = f"{index + 1:03d}_{image_name}.md"
    md_path = output_dir / md_filename

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not result.success:
        content = f"""---
source_image: "{Path(result.image_path).name}"
ocr_provider: "{result.provider}"
ocr_timestamp: "{timestamp}"
status: "failed"
error: "{result.error}"
---

# OCR FAILED: {Path(result.image_path).name}

> Recognition failed. Error: {result.error}

<!-- You can manually edit this file and re-run the summarizer. -->
"""
    else:
        content = f"""---
source_image: "{Path(result.image_path).name}"
ocr_provider: "{result.provider}"
ocr_confidence: {result.confidence}
ocr_timestamp: "{timestamp}"
status: "recognized"
word_count: {result.word_count}
---

# {image_name}

{result.text}

<!-- You can manually edit this file and re-run the summarizer. -->
<!-- Metadata above (between ---) is used by the summarizer. -->
"""

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(content)

    return md_path


def update_markdown(md_path: str | Path, new_content: str):
    """
    Update an existing Markdown file's content while preserving YAML front matter.
    Used when user manually edits the recognized text.
    """
    md_path = Path(md_path)
    if not md_path.exists():
        raise FileNotFoundError(f"Markdown file not found: {md_path}")

    with open(md_path, "r", encoding="utf-8") as f:
        existing = f.read()

    # Preserve front matter
    if existing.startswith("---"):
        parts = existing.split("---", 2)
        if len(parts) >= 3:
            front_matter = parts[1]
            new_full = f"---{front_matter}---\n\n{new_content}\n"
        else:
            new_full = new_content
    else:
        new_full = new_content

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(new_full)
