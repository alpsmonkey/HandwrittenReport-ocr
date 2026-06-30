# Handwritten Report OCR System

## Overview
A comprehensive Agent system for OCR recognition of handwritten reports, with Markdown output, HTML preview, and fixed-format summarization. Features an interactive 3-step initialization wizard.

## Architecture

```
handwritten-report-ocr/
├── config/
│   ├── agents/               # Agent configuration files
│   │   ├── orchestrator.md   # Main orchestrator agent
│   │   ├── file_scanner.md   # File scanning sub-agent
│   │   ├── ocr_worker.md     # OCR processing sub-agent
│   │   ├── summarizer.md     # Summary generation sub-agent
│   │   └── formatter.md      # Fixed-format output sub-agent
│   └── ocr_config.yaml       # OCR provider configuration
├── src/
│   ├── ocr/                  # OCR abstraction layer (API interface)
│   │   ├── base.py           # Abstract base class & interfaces
│   │   ├── local_provider.py      # Local Tesseract OCR
│   │   ├── tencent_provider.py    # Tencent Cloud OCR
│   │   ├── baidu_provider.py      # Baidu Cloud OCR
│   │   ├── custom_http_provider.py # Generic HTTP OCR (plug-in any service)
│   │   ├── mock_provider.py       # Mock provider for testing
│   │   └── __init__.py       # Provider registry & factory
│   ├── interactive.py        # Interactive 3-step initialization wizard
│   ├── scanner.py            # File scanner
│   ├── markdown_writer.py    # Markdown file generator
│   ├── summarizer.py         # HTML & fixed-format summarizer
│   └── main.py               # Main orchestrator entry point
├── templates/
│   ├── fixed_format.md       # Default output format template
│   ├── user_format.md        # Saved user template (auto-generated)
│   └── .user_template_path   # Reference to external template path
├── input/                    # Place handwritten report images here
├── output/
│   ├── markdown/             # Individual OCR Markdown files
│   ├── html/                 # HTML summary preview
│   └── formatted/            # Fixed-format final output
├── logs/                     # Processing logs
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

For local OCR (Tesseract), also install the engine:
- **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
- **macOS**: `brew install tesseract tesseract-lang`
- **Linux**: `sudo apt install tesseract-ocr tesseract-ocr-chi-sim`

### 2. Run the Interactive Wizard (default)
```bash
python src/main.py
```

The wizard guides you through 3 steps:

**Step 1 — Select input folder:**
```
[Step 1/3] Select input folder
  Folder path (or press Enter for current):
  > /path/to/your/reports

  [OK] Found 5 image file(s):
       1. report_001.jpg  (1024.5 KB)
       2. report_002.png  (2048.0 KB)
       ...
```

**Step 2 — Select OCR method:**
```
[Step 2/3] Select OCR method
  1. Local OCR (Tesseract)     - No API key, runs on your machine
  2. Tencent Cloud OCR         - Requires API key
  3. Baidu Cloud OCR           - Requires API key
  4. Custom HTTP OCR           - Connect to any third-party service
  5. Mock (testing only)       - Generates fake results, no OCR

  Select option (1-5) [default: 5]:
```

**Step 3 — Provide output format:**
```
[Step 3/3] Provide fixed output format
  1. Use built-in default template
  2. Specify a template file path (.md)
  3. Paste template content inline (type END on a new line to finish)

  Select option (1-3) [default: 1]:
```

After confirmation, the system runs the full pipeline automatically.

### 3. Quick Mode (skip wizard)
```bash
python src/main.py --quick
python src/main.py --quick --provider tencent
```

### 4. Review & Edit
Open `output/html/summary.html` in a browser. If OCR results have errors:
- Edit the corresponding `.md` file in `output/markdown/`
- Re-run: `python src/main.py --resummarize`
- Repeat until satisfied

### 5. Generate Fixed-Format Output
```bash
python src/main.py --format
```
Uses the template saved during the wizard. Or specify a different one:
```bash
python src/main.py --format --template templates/your_format.md
```

## Command Reference

| Command | Description |
|---------|-------------|
| `python src/main.py` | Interactive 3-step wizard (default) |
| `python src/main.py --quick` | Quick run with config defaults |
| `python src/main.py --quick --provider local` | Quick run with specific provider |
| `python src/main.py --resummarize` | Re-summarize after editing Markdown |
| `python src/main.py --format` | Generate fixed-format output |
| `python src/main.py --format --template path` | Format with custom template |

## OCR Providers

| Provider | Type | Requirements |
|----------|------|-------------|
| **local** (Tesseract) | Local | Tesseract engine + pytesseract + Pillow |
| **tencent** | API | tencentcloud-sdk-python + API Key |
| **baidu** | API | requests + API Key |
| **custom_http** | API | requests + service endpoint |
| **mock** | Local | None (for testing) |

### Switching Providers (quick mode)
Edit `config/ocr_config.yaml`:
```yaml
active: local  # local | tencent | baidu | custom_http | mock
```

### Adding a New Provider
1. Create `src/ocr/your_provider.py`
2. Inherit from `BaseOCRProvider`
3. Implement `recognize()` and `health_check()`
4. Register in `src/ocr/__init__.py`
5. Add config in `config/ocr_config.yaml`

## Template Placeholders

| Placeholder | Replaced with |
|------------|---------------|
| `{{timestamp}}` | Generation timestamp |
| `{{total_reports}}` | Total number of reports |
| `{{report_sections}}` | Auto-generated per-report sections |
| `{{all_content}}` | All content concatenated |

## Agent Architecture

| Agent | Type | Role |
|-------|------|------|
| Orchestrator | reasoning | Main coordinator, manages workflow |
| File Scanner | Explore | Scan directory, validate files |
| OCR Worker | general-purpose | Execute OCR, write Markdown |
| Summarizer | general-purpose | Generate HTML summary |
| Formatter | general-purpose | Generate fixed-format output |

## Iteration Workflow

```
Wizard Step 1 (folder) -> Step 2 (OCR) -> Step 3 (format)
    |
    v
Scan -> OCR -> Markdown -> HTML Preview
                              |
                    User reviews HTML
                              |
                 +------------+------------+
                 |                         |
            Edit Markdown              Approve
                 |                         |
          Re-summarize HTML          Fixed Format Output
                 |
          Review again...
```
