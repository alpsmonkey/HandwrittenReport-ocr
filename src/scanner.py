"""
File Scanner
=============
Scans input directory for handwritten report images.
Returns a sorted list of image file paths.
"""

from pathlib import Path
from typing import List
import yaml


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".pdf"}


def load_config(config_path: str | Path = "config/ocr_config.yaml") -> dict:
    """Load OCR configuration from YAML file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def scan_directory(input_dir: str | Path, config: dict | None = None) -> List[Path]:
    """
    Scan a directory for handwritten report images.
    
    Args:
        input_dir: Directory to scan.
        config: Optional config dict with supported_extensions.
        
    Returns:
        Sorted list of image file paths.
    """
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    if config and "settings" in config:
        exts = set(config["settings"].get("supported_extensions", []))
    else:
        exts = SUPPORTED_EXTENSIONS

    max_size_mb = config.get("settings", {}).get("max_file_size_mb", 20) if config else 20
    max_size_bytes = max_size_mb * 1024 * 1024

    files = []
    for f in input_dir.rglob("*"):
        if f.is_file() and f.suffix.lower() in exts:
            if f.stat().st_size <= max_size_bytes:
                files.append(f)
            # Skip oversized files silently for now

    files.sort(key=lambda x: x.name)
    return files


def print_scan_report(files: List[Path], input_dir: str | Path):
    """Print a summary of scanned files."""
    print(f"\n{'='*60}")
    print(f"  File Scan Report")
    print(f"  Input: {input_dir}")
    print(f"  Found: {len(files)} file(s)")
    print(f"{'='*60}")
    for i, f in enumerate(files, 1):
        size_kb = f.stat().st_size / 1024
        print(f"  {i:3d}. {f.name}  ({size_kb:.1f} KB)")
    print(f"{'='*60}\n")
