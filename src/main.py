"""
Main Orchestrator
==================
Entry point for the handwritten report OCR system.

Modes:
  --init (default)    Interactive 3-step wizard: folder -> OCR -> format
  --resummarize       Re-summarize from existing Markdown (after edits)
  --format            Generate fixed-format output only
  --quick             Skip wizard, use config/ocr_config.yaml defaults

Usage:
    python src/main.py                    # Interactive wizard (default)
    python src/main.py --quick            # Quick run with config defaults
    python src/main.py --resummarize      # Re-summarize after editing Markdown
    python src/main.py --format           # Generate fixed-format output
    python src/main.py --format --template templates/my_format.md
"""

import argparse
import sys
import yaml
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ocr import create_provider, OCRConfig, list_providers
from src.scanner import scan_directory, load_config, print_scan_report
from src.markdown_writer import generate_markdown
from src.summarizer import (
    collect_markdown_files,
    generate_html_summary,
    generate_formatted_summary,
)
from src.interactive import InteractiveWizard, PipelineConfig


def run_interactive_pipeline(config_path: str = "config/ocr_config.yaml"):
    """
    Interactive pipeline: wizard -> scan -> OCR -> Markdown -> HTML
    
    The wizard collects 3 pieces of information:
    1. Input folder path
    2. OCR method (local/API)
    3. Fixed output format template
    
    Then runs the full pipeline with the collected config.
    """
    wizard = InteractiveWizard()
    user_config = wizard.run()

    print("\n[1/6] Loading base configuration...")
    base_config = load_config(config_path)

    print("\n[2/6] Scanning input directory...")
    input_dir = Path(user_config.input_dir)
    files = scan_directory(input_dir, base_config)

    if not files:
        print("  No image files found in the selected folder.")
        print("  Please verify the folder contains supported image files.")
        return

    print_scan_report(files, input_dir)

    print("[3/6] Initializing OCR provider...")
    ocr_config = OCRConfig(
        provider_name=user_config.ocr_provider,
        api_key=user_config.ocr_api_key,
        api_secret=user_config.ocr_api_secret,
        endpoint=user_config.ocr_endpoint,
        language="zh-CN",
        options=user_config.ocr_options,
    )
    provider = create_provider(ocr_config)
    print(f"  Provider: {provider}")

    if not provider.health_check():
        print(f"  [!] Provider health check failed.")
        if user_config.ocr_provider == "local":
            print(f"      Tesseract may not be installed or not in PATH.")
            print(f"      Download: https://github.com/UB-Mannheim/tesseract/wiki")
            print(f"      Or set tesseract_cmd in config/ocr_config.yaml")
            proceed = input("  Fall back to mock provider? (Y/n): ").strip().lower()
            if proceed != "n":
                from src.ocr.mock_provider import MockOCRProvider
                provider = MockOCRProvider(OCRConfig(provider_name="mock"))
                print(f"  Switched to: {provider}")
            else:
                print("  Aborted.")
                return
        elif user_config.ocr_provider in ("tencent", "baidu", "custom_http"):
            print(f"      Check API credentials and network connection.")
            proceed = input("  Fall back to mock provider? (Y/n): ").strip().lower()
            if proceed != "n":
                from src.ocr.mock_provider import MockOCRProvider
                provider = MockOCRProvider(OCRConfig(provider_name="mock"))
                print(f"  Switched to: {provider}")
            else:
                print("  Aborted.")
                return

    print(f"\n[4/6] Running OCR on {len(files)} image(s)...")
    md_dir = PROJECT_ROOT / "output" / "markdown"
    # Clear previous markdown files for clean run
    if md_dir.exists():
        for old_file in md_dir.glob("*.md"):
            old_file.unlink()
    
    md_files = []
    for i, img_path in enumerate(files):
        print(f"  [{i+1}/{len(files)}] OCR: {img_path.name} ...", end=" ")
        result = provider.recognize(img_path)

        if result.success:
            print(f"OK ({result.word_count} words, conf={result.confidence:.1f})")
        else:
            print(f"FAILED: {result.error}")

        md_path = generate_markdown(result, md_dir, index=i)
        md_files.append(md_path)
        print(f"         -> {md_path.name}")

    print(f"\n  Markdown files written: {len(md_files)}")
    print(f"  Location: {md_dir}")

    print("\n[5/6] Generating HTML summary...")
    documents = collect_markdown_files(md_dir)
    html_path = PROJECT_ROOT / "output" / "html" / "summary.html"
    generate_html_summary(documents, html_path)
    print(f"  HTML summary: {html_path}")

    # Save user's format template for later --format use
    _save_format_template(user_config)

    print("\n[6/6] Pipeline complete!")
    print(f"\n  Next steps:")
    print(f"  1. Review the HTML summary: {html_path}")
    print(f"  2. Edit any Markdown files in: {md_dir}")
    print(f"  3. Re-run: python src/main.py --resummarize")
    print(f"  4. After confirming, run: python src/main.py --format")
    print()


def _save_format_template(user_config: PipelineConfig):
    """Save the user's format template for later --format runs."""
    template_dir = PROJECT_ROOT / "templates"
    template_dir.mkdir(parents=True, exist_ok=True)

    if user_config.format_template_path:
        # User specified a file path - save a reference
        ref_path = template_dir / ".user_template_path"
        ref_path.write_text(user_config.format_template_path, encoding="utf-8")
    else:
        # User entered inline or chose default - save content
        template_path = template_dir / "user_format.md"
        template_path.write_text(user_config.format_template, encoding="utf-8")
        # Remove any stale path reference
        ref_path = template_dir / ".user_template_path"
        if ref_path.exists():
            ref_path.unlink()


def _load_format_template() -> tuple:
    """
    Load the saved format template.
    Returns (template_content, template_path).
    """
    template_dir = PROJECT_ROOT / "templates"

    # Check for path reference first
    ref_path = template_dir / ".user_template_path"
    if ref_path.exists():
        path_str = ref_path.read_text(encoding="utf-8").strip()
        p = Path(path_str)
        if p.exists():
            return p.read_text(encoding="utf-8"), str(p)

    # Fall back to saved user template
    user_template = template_dir / "user_format.md"
    if user_template.exists():
        return user_template.read_text(encoding="utf-8"), str(user_template)

    # Fall back to default
    default_template = template_dir / "fixed_format.md"
    if default_template.exists():
        return default_template.read_text(encoding="utf-8"), str(default_template)

    # Last resort: built-in default
    return "", ""


def run_quick_pipeline(
    input_dir: str = "input",
    config_path: str = "config/ocr_config.yaml",
    provider_name: str | None = None,
):
    """Quick pipeline using config file defaults (no interactive wizard)."""
    print("\n[1/6] Loading configuration...")
    config = load_config(config_path)

    active = provider_name or config.get("active", "mock")
    provider_config = config.get("providers", {}).get(active, {})

    print(f"  Active provider: {active}")

    print("\n[2/6] Scanning input directory...")
    input_dir = PROJECT_ROOT / input_dir
    files = scan_directory(input_dir, config)

    if not files:
        print("  No image files found. Place images in input/ directory.")
        return

    print_scan_report(files, input_dir)

    print("[3/6] Initializing OCR provider...")
    ocr_config = OCRConfig(
        provider_name=provider_config.get("provider_name", active),
        api_key=provider_config.get("api_key", ""),
        api_secret=provider_config.get("api_secret", ""),
        endpoint=provider_config.get("endpoint", ""),
        language=provider_config.get("language", "zh-CN"),
        options=provider_config.get("options", {}),
    )
    provider = create_provider(ocr_config)
    print(f"  Provider ready: {provider}")

    if not provider.health_check():
        print(f"  [!] Health check failed, falling back to mock...")
        from src.ocr.mock_provider import MockOCRProvider
        provider = MockOCRProvider(OCRConfig(provider_name="mock"))

    print(f"\n[4/6] Running OCR on {len(files)} image(s)...")
    md_dir = PROJECT_ROOT / "output" / "markdown"
    if md_dir.exists():
        for old_file in md_dir.glob("*.md"):
            old_file.unlink()
    
    md_files = []
    for i, img_path in enumerate(files):
        print(f"  [{i+1}/{len(files)}] OCR: {img_path.name} ...", end=" ")
        result = provider.recognize(img_path)
        if result.success:
            print(f"OK ({result.word_count} words)")
        else:
            print(f"FAILED: {result.error}")
        md_path = generate_markdown(result, md_dir, index=i)
        md_files.append(md_path)

    print(f"\n[5/6] Generating HTML summary...")
    documents = collect_markdown_files(md_dir)
    html_path = PROJECT_ROOT / "output" / "html" / "summary.html"
    generate_html_summary(documents, html_path)
    print(f"  HTML summary: {html_path}")

    print(f"\n[6/6] Pipeline complete!")
    print(f"  Review: {html_path}")
    print(f"  Edit MD: {md_dir}")
    print(f"  Re-run: python src/main.py --resummarize")
    print(f"  Format: python src/main.py --format")
    print()


def run_resummarize(md_dir: str = "output/markdown"):
    """Re-summarize from existing Markdown files after user edits."""
    print("\n[Resummarize] Collecting Markdown files...")
    md_dir = PROJECT_ROOT / md_dir
    documents = collect_markdown_files(md_dir)

    if not documents:
        print(f"  No Markdown files found in {md_dir}")
        return

    print(f"  Found {len(documents)} Markdown file(s)")
    for doc in documents:
        status = doc["front_matter"].get("status", "unknown")
        print(f"    - {doc['file_name']} [{status}]")

    print("\n[Resummarize] Regenerating HTML summary...")
    html_path = PROJECT_ROOT / "output" / "html" / "summary.html"
    generate_html_summary(documents, html_path)
    print(f"  HTML summary updated: {html_path}")
    print(f"\n  If satisfied, run: python src/main.py --format")
    print()


def run_format(template_path: str | None = None):
    """Generate fixed-format output using saved or specified template."""
    print("\n[Format] Collecting Markdown files...")
    md_dir = PROJECT_ROOT / "output" / "markdown"
    documents = collect_markdown_files(md_dir)

    if not documents:
        print(f"  No Markdown files found in {md_dir}")
        return

    print(f"  Found {len(documents)} Markdown file(s)")

    # Determine template source
    if template_path:
        template_path = PROJECT_ROOT / template_path
        if not template_path.exists():
            print(f"  [!] Template not found: {template_path}")
            print(f"  Using saved/default template.")
            template_content, saved_path = _load_format_template()
            template_path = saved_path or None
        else:
            template_content = template_path.read_text(encoding="utf-8")
            print(f"  Using template: {template_path}")
    else:
        template_content, saved_path = _load_format_template()
        if saved_path:
            print(f"  Using saved template: {saved_path}")
        else:
            print(f"  Using built-in default template")

    print("\n[Format] Generating fixed-format summary...")
    output_path = PROJECT_ROOT / "output" / "formatted" / "summary_formatted.md"
    generate_formatted_summary(documents, output_path, template_path if template_path and Path(template_path).exists() else None)

    # If template_content was loaded inline (no file path), write it
    if template_content and not template_path:
        # Use the content directly via a temp approach
        generate_formatted_summary_inline(documents, output_path, template_content)

    print(f"  Formatted output: {output_path}")
    print(f"\n  Done!")
    print()


def generate_formatted_summary_inline(documents, output_path, template_content):
    """Generate formatted output using inline template content."""
    from src.summarizer import parse_markdown_file
    from datetime import datetime

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(documents)

    report_sections = []
    for i, doc in enumerate(documents, 1):
        fm = doc["front_matter"]
        section = f"""### Report {i}
- **Source Image:** {fm.get('source_image', 'N/A')}
- **OCR Status:** {fm.get('status', 'unknown')}
- **Confidence:** {fm.get('ocr_confidence', 'N/A')}
- **Content:**
{doc['content']}
"""
        report_sections.append(section)

    result = template_content
    result = result.replace("{{timestamp}}", timestamp)
    result = result.replace("{{total_reports}}", str(total))
    result = result.replace("{{report_sections}}", "\n---\n".join(report_sections))

    all_content = "\n\n".join([d["content"] for d in documents])
    result = result.replace("{{all_content}}", all_content)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)


def main():
    parser = argparse.ArgumentParser(
        description="Handwritten Report OCR System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python src/main.py                        # Interactive wizard (default)
  python src/main.py --quick                # Quick run with config defaults
  python src/main.py --resummarize          # Re-summarize after editing Markdown
  python src/main.py --format               # Generate fixed-format output
  python src/main.py --format --template templates/my_format.md
        """,
    )
    parser.add_argument(
        "--quick", action="store_true",
        help="Skip wizard, use config/ocr_config.yaml defaults"
    )
    parser.add_argument(
        "--input", default="input",
        help="Input directory (for --quick mode)"
    )
    parser.add_argument(
        "--provider", default=None,
        help="OCR provider (for --quick mode: local|tencent|baidu|custom_http|mock)"
    )
    parser.add_argument(
        "--resummarize", action="store_true",
        help="Re-summarize from existing Markdown files"
    )
    parser.add_argument(
        "--format", action="store_true",
        help="Generate fixed-format output"
    )
    parser.add_argument(
        "--template", default=None,
        help="Path to custom format template (for --format mode)"
    )
    parser.add_argument(
        "--config", default="config/ocr_config.yaml",
        help="Path to OCR config file"
    )

    args = parser.parse_args()

    if args.resummarize:
        run_resummarize()
    elif args.format:
        run_format(template_path=args.template)
    elif args.quick:
        run_quick_pipeline(
            input_dir=args.input,
            config_path=args.config,
            provider_name=args.provider,
        )
    else:
        # Default: interactive wizard
        run_interactive_pipeline(config_path=args.config)


if __name__ == "__main__":
    main()
