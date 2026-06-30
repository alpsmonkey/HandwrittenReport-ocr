"""
Interactive Initialization Wizard
=================================
Three-step guided setup:
  Step 1: Select input folder path
  Step 2: Choose OCR method (local / API)
  Step 3: Provide fixed output format template

Usage:
    from src.interactive import InteractiveWizard
    wizard = InteractiveWizard()
    config = wizard.run()
"""

import os
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class PipelineConfig:
    """Configuration collected by the interactive wizard."""
    input_dir: str = ""
    ocr_provider: str = "mock"
    ocr_api_key: str = ""
    ocr_api_secret: str = ""
    ocr_endpoint: str = ""
    ocr_options: Dict[str, Any] = field(default_factory=dict)
    format_template: str = ""
    format_template_path: str = ""


class InteractiveWizard:
    """Interactive CLI wizard for project initialization."""

    BANNER = """
====================================================================
    Handwritten Report OCR System - Initialization
====================================================================
"""

    def run(self) -> PipelineConfig:
        """Run the full 3-step wizard. Returns PipelineConfig."""
        print(self.BANNER)

        config = PipelineConfig()

        # Step 1: Input folder
        config.input_dir = self._step1_select_folder()

        # Step 2: OCR method
        ocr_config = self._step2_select_ocr()
        config.ocr_provider = ocr_config["provider"]
        config.ocr_api_key = ocr_config.get("api_key", "")
        config.ocr_api_secret = ocr_config.get("api_secret", "")
        config.ocr_endpoint = ocr_config.get("endpoint", "")
        config.ocr_options = ocr_config.get("options", {})

        # Step 3: Output format
        config.format_template, config.format_template_path = self._step3_select_format()

        # Summary
        self._print_summary(config)
        return config

    # ------------------------------------------------------------------
    # Step 1: Select input folder
    # ------------------------------------------------------------------
    def _step1_select_folder(self) -> str:
        print("\n[Step 1/3] Select input folder")
        print("-" * 60)
        print("  Please specify the folder containing handwritten report images.")
        print("  Supported formats: .jpg, .jpeg, .png, .bmp, .tiff, .tif, .pdf")
        print()

        while True:
            # Show current directory as hint
            cwd = os.getcwd()
            user_input = input(f"  Folder path (or press Enter for current: {cwd}):\n  > ").strip()

            if not user_input:
                folder = cwd
            else:
                # Remove quotes if user pasted a quoted path
                folder = user_input.strip('"').strip("'")

            folder_path = Path(folder)

            if not folder_path.exists():
                print(f"  [!] Path does not exist: {folder}")
                print(f"  Please try again.\n")
                continue

            if not folder_path.is_dir():
                print(f"  [!] Not a directory: {folder}")
                print(f"  Please try again.\n")
                continue

            # Check for image files
            supported = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".pdf"}
            found = [f for f in folder_path.rglob("*") if f.suffix.lower() in supported and f.is_file()]

            if found:
                print(f"\n  [OK] Found {len(found)} image file(s):")
                for i, f in enumerate(found[:10], 1):
                    size_kb = f.stat().st_size / 1024
                    print(f"       {i}. {f.name}  ({size_kb:.1f} KB)")
                if len(found) > 10:
                    print(f"       ... and {len(found) - 10} more")
                print(f"\n  Selected: {folder}")
                return str(folder_path)
            else:
                print(f"\n  [!] No supported image files found in: {folder}")
                print(f"  Please choose a folder with handwritten report images.")
                retry = input("  Try another folder? (Y/n): ").strip().lower()
                if retry == "n":
                    print(f"  Continuing with empty input folder: {folder}")
                    return str(folder_path)
                print()

    # ------------------------------------------------------------------
    # Step 2: Select OCR method
    # ------------------------------------------------------------------
    def _step2_select_ocr(self) -> dict:
        print("\n[Step 2/3] Select OCR method")
        print("-" * 60)
        print("  1. Local OCR (Tesseract)     - No API key, runs on your machine")
        print("  2. Tencent Cloud OCR         - Requires API key")
        print("  3. Baidu Cloud OCR           - Requires API key")
        print("  4. Custom HTTP OCR           - Connect to any third-party service")
        print("  5. Mock (testing only)       - Generates fake results, no OCR")
        print()

        while True:
            choice = input("  Select option (1-5) [default: 5]: ").strip()

            if not choice:
                choice = "5"

            if choice == "1":
                return self._config_local()
            elif choice == "2":
                return self._config_tencent()
            elif choice == "3":
                return self._config_baidu()
            elif choice == "4":
                return self._config_custom_http()
            elif choice == "5":
                return {"provider": "mock"}
            else:
                print("  [!] Invalid choice. Please enter 1-5.")

    def _config_local(self) -> dict:
        print("\n  --- Local OCR (Tesseract) Configuration ---")
        print("  Requires: Tesseract engine installed + pytesseract + Pillow")
        print("  Download: https://github.com/UB-Mannheim/tesseract/wiki")
        print()

        tesseract_cmd = input(
            "  Tesseract path (press Enter to auto-detect,\n"
            "  or enter full path e.g. C:/Program Files/Tesseract-OCR/tesseract.exe):\n  > "
        ).strip()

        lang = input("  Language pack (press Enter for 'chi_sim+eng'):\n  > ").strip()
        if not lang:
            lang = "chi_sim+eng"

        print(f"\n  [OK] Local OCR configured")
        print(f"       Engine: {tesseract_cmd or 'auto-detect'}")
        print(f"       Language: {lang}")

        return {
            "provider": "local",
            "options": {
                "tesseract_cmd": tesseract_cmd,
                "lang": lang,
                "config": "--psm 6",
            }
        }

    def _config_tencent(self) -> dict:
        print("\n  --- Tencent Cloud OCR Configuration ---")
        print("  Docs: https://cloud.tencent.com/document/product/866/36210")
        print()

        api_key = input("  SecretId:\n  > ").strip()
        api_secret = input("  SecretKey:\n  > ").strip()
        region = input("  Region (press Enter for 'ap-guangzhou'):\n  > ").strip()
        if not region:
            region = "ap-guangzhou"

        print(f"\n  [OK] Tencent OCR configured (region: {region})")

        return {
            "provider": "tencent",
            "api_key": api_key,
            "api_secret": api_secret,
            "endpoint": "ocr.tencentcloudapi.com",
            "options": {"region": region},
        }

    def _config_baidu(self) -> dict:
        print("\n  --- Baidu Cloud OCR Configuration ---")
        print("  Docs: https://cloud.baidu.com/doc/OCR/s/Ck3h7y2ia")
        print()

        api_key = input("  API Key:\n  > ").strip()
        api_secret = input("  Secret Key:\n  > ").strip()

        print(f"\n  [OK] Baidu OCR configured")

        return {
            "provider": "baidu",
            "api_key": api_key,
            "api_secret": api_secret,
            "endpoint": "https://aip.baidubce.com",
            "options": {
                "token_url": "https://aip.baidubce.com/oauth/2.0/token",
                "ocr_url": "https://aip.baidubce.com/rest/2.0/ocr/v1/handwriting",
            },
        }

    def _config_custom_http(self) -> dict:
        print("\n  --- Custom HTTP OCR Configuration ---")
        print("  Connect to any third-party OCR service via HTTP")
        print()

        endpoint = input("  API endpoint URL:\n  > ").strip()
        api_key = input("  API key (press Enter if none):\n  > ").strip()
        auth_header = input("  Auth header name (press Enter for 'Authorization'):\n  > ").strip()
        auth_prefix = input("  Auth prefix (press Enter for 'Bearer '):\n  > ").strip()
        text_path = input("  Response text path (press Enter for 'data.text'):\n  > ").strip()
        conf_path = input("  Response confidence path (press Enter for 'data.confidence'):\n  > ").strip()

        options = {
            "method": "POST",
            "image_field": "image",
            "auth_header": auth_header or "Authorization",
            "auth_prefix": auth_prefix or "Bearer ",
            "response_text_path": text_path or "data.text",
            "response_confidence_path": conf_path or "data.confidence",
            "base64_encode": True,
        }

        print(f"\n  [OK] Custom HTTP OCR configured")
        print(f"       Endpoint: {endpoint}")

        return {
            "provider": "custom_http",
            "api_key": api_key,
            "endpoint": endpoint,
            "options": options,
        }

    # ------------------------------------------------------------------
    # Step 3: Provide output format
    # ------------------------------------------------------------------
    def _step3_select_format(self) -> tuple:
        """
        Returns (template_content, template_path).
        template_path is empty string if using inline template.
        """
        print("\n[Step 3/3] Provide fixed output format")
        print("-" * 60)
        print("  How would you like to define the output format?")
        print("  1. Use built-in default template")
        print("  2. Specify a template file path (.md)")
        print("  3. Paste template content inline (type END on a new line to finish)")
        print()

        while True:
            choice = input("  Select option (1-3) [default: 1]: ").strip()
            if not choice:
                choice = "1"

            if choice == "1":
                template = self._get_default_template()
                print(f"\n  [OK] Using built-in default template")
                print(f"  Available placeholders: {{{{timestamp}}}}, {{{{total_reports}}}}, {{{{report_sections}}}}, {{{{all_content}}}}")
                return template, ""

            elif choice == "2":
                path = input("  Template file path (.md):\n  > ").strip().strip('"').strip("'")
                if not path:
                    print("  [!] Path cannot be empty.")
                    continue
                p = Path(path)
                if not p.exists():
                    print(f"  [!] File not found: {path}")
                    continue
                content = p.read_text(encoding="utf-8")
                print(f"\n  [OK] Template loaded from: {path}")
                print(f"       Size: {len(content)} chars")
                return content, str(p)

            elif choice == "3":
                print("\n  Paste your template below.")
                print("  Type 'END' on a new line to finish:")
                print("  " + "-" * 56)
                lines = []
                while True:
                    line = input()
                    if line.strip() == "END":
                        break
                    lines.append(line)
                template = "\n".join(lines)
                if not template.strip():
                    print("  [!] Template is empty. Please try again.")
                    continue
                print(f"\n  [OK] Template captured ({len(template)} chars)")
                print(f"  Available placeholders: {{{{timestamp}}}}, {{{{total_reports}}}}, {{{{report_sections}}}}, {{{{all_content}}}}")
                return template, ""

            else:
                print("  [!] Invalid choice. Please enter 1-3.")

    def _get_default_template(self) -> str:
        return """# ============================================================
# 手写报告汇总
# ============================================================

**生成时间:** {{timestamp}}
**报告总数:** {{total_reports}} 份

---

## 报告内容汇总

{{report_sections}}

---

## 备注
- 本文件由手写报告OCR系统自动生成
- 如需修改，请编辑 output/markdown/ 目录下的对应Markdown文件后重新运行
- OCR识别结果可能存在误差，请人工校对关键数据
"""

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    def _print_summary(self, config: PipelineConfig):
        print("\n" + "=" * 60)
        print("  Configuration Summary")
        print("=" * 60)
        print(f"  Input folder:    {config.input_dir}")
        print(f"  OCR provider:    {config.ocr_provider}")
        if config.ocr_api_key:
            masked = config.ocr_api_key[:4] + "****" if len(config.ocr_api_key) > 4 else "****"
            print(f"  API key:         {masked}")
        if config.ocr_endpoint:
            print(f"  Endpoint:        {config.ocr_endpoint}")
        if config.ocr_options:
            for k, v in config.ocr_options.items():
                print(f"  {k}: {v}")
        if config.format_template_path:
            print(f"  Format template: {config.format_template_path}")
        else:
            print(f"  Format template: (inline, {len(config.format_template)} chars)")
        print("=" * 60)

        confirm = input("\n  Start processing? (Y/n): ").strip().lower()
        if confirm == "n":
            print("  Aborted by user.")
            sys.exit(0)
        print()
