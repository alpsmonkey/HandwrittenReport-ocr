"""
Summarizer
===========
Reads all Markdown files from output/markdown/, generates:
1. HTML summary for visual preview
2. Fixed-format summary (user-provided template)
"""

import re
import yaml
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


def parse_markdown_file(md_path: str | Path) -> dict:
    """
    Parse a Markdown file with YAML front matter.
    
    Returns dict with:
        - front_matter: metadata dict
        - content: body text (without front matter)
        - title: extracted from first H1 or filename
    """
    md_path = Path(md_path)
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()

    front_matter = {}
    content = text

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            front_matter = yaml.safe_load(parts[1]) or {}
            content = parts[2].strip()

    # Extract title from first H1
    title = md_path.stem
    h1_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    if h1_match:
        title = h1_match.group(1).strip()

    return {
        "front_matter": front_matter,
        "content": content,
        "title": title,
        "file_path": str(md_path),
        "file_name": md_path.name,
    }


def collect_markdown_files(md_dir: str | Path) -> List[dict]:
    """Collect and parse all Markdown files from a directory."""
    md_dir = Path(md_dir)
    if not md_dir.exists():
        return []

    files = sorted(md_dir.glob("*.md"))
    return [parse_markdown_file(f) for f in files]


def generate_summary_text(documents: List[dict]) -> str:
    """
    Generate a consolidated summary text from all documents.
    This is the AI-ready prompt text that can be sent to an LLM.
    """
    parts = []
    parts.append(f"# Handwritten Report Summary")
    parts.append(f"")
    parts.append(f"**Total Reports:** {len(documents)}")
    parts.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    parts.append(f"")
    parts.append(f"---")
    parts.append(f"")

    for i, doc in enumerate(documents, 1):
        fm = doc["front_matter"]
        status = fm.get("status", "unknown")
        parts.append(f"## Report {i}: {doc['title']}")
        parts.append(f"")
        parts.append(f"- **Source:** {fm.get('source_image', 'N/A')}")
        parts.append(f"- **Status:** {status}")
        if fm.get("ocr_confidence"):
            parts.append(f"- **OCR Confidence:** {fm.get('ocr_confidence')}")
        parts.append(f"- **File:** {doc['file_name']}")
        parts.append(f"")
        parts.append(f"### Content")
        parts.append(f"```")
        parts.append(doc["content"])
        parts.append(f"```")
        parts.append(f"")
        parts.append(f"---")
        parts.append(f"")

    return "\n".join(parts)


def generate_html_summary(
    documents: List[dict],
    output_path: str | Path,
    template_path: str | Path | None = None,
) -> Path:
    """
    Generate an HTML summary page for visual preview.
    
    Args:
        documents: List of parsed document dicts.
        output_path: Where to write the HTML file.
        template_path: Optional custom HTML template.
        
    Returns:
        Path to the generated HTML file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(documents)
    success_count = sum(1 for d in documents if d["front_matter"].get("status") == "recognized")
    failed_count = total - success_count

    # Build document cards
    cards_html = ""
    for i, doc in enumerate(documents, 1):
        fm = doc["front_matter"]
        status = fm.get("status", "unknown")
        status_class = "status-success" if status == "recognized" else "status-failed"
        status_label = "OK" if status == "recognized" else "FAILED"

        confidence = fm.get("ocr_confidence", 0)
        if isinstance(confidence, (int, float)) and confidence > 0:
            conf_display = f"{confidence:.1f}%"
        else:
            conf_display = "N/A"

        # Escape content for HTML
        content_escaped = doc["content"].replace("<", "&lt;").replace(">", "&gt;")

        cards_html += f"""
        <div class="card" id="report-{i}">
            <div class="card-header">
                <span class="badge {status_class}">{status_label}</span>
                <span class="report-title">Report {i}: {doc['title']}</span>
                <span class="report-meta">{fm.get('source_image', 'N/A')}</span>
            </div>
            <div class="card-body">
                <div class="meta-row">
                    <span>File: <code>{doc['file_name']}</code></span>
                    <span>Confidence: <strong>{conf_display}</strong></span>
                    <span>Provider: {fm.get('ocr_provider', 'N/A')}</span>
                </div>
                <pre class="content-block">{content_escaped}</pre>
            </div>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>OCR Summary Report - {timestamp}</title>
    <style>
        :root {{
            --bg: #f5f7fa;
            --card-bg: #ffffff;
            --primary: #2c3e50;
            --accent: #3498db;
            --success: #27ae60;
            --danger: #e74c3c;
            --border: #e0e6ed;
            --text: #2c3e50;
            --text-muted: #7f8c8d;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.6;
            padding: 24px;
        }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        .header {{
            background: var(--card-bg);
            border-radius: 12px;
            padding: 28px 32px;
            margin-bottom: 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }}
        .header h1 {{
            font-size: 24px;
            color: var(--primary);
            margin-bottom: 8px;
        }}
        .header .subtitle {{
            color: var(--text-muted);
            font-size: 14px;
        }}
        .stats {{
            display: flex;
            gap: 16px;
            margin-top: 20px;
        }}
        .stat-box {{
            flex: 1;
            background: var(--bg);
            border-radius: 8px;
            padding: 16px 20px;
            text-align: center;
        }}
        .stat-box .number {{
            font-size: 28px;
            font-weight: 700;
            color: var(--primary);
        }}
        .stat-box .label {{
            font-size: 12px;
            color: var(--text-muted);
            margin-top: 4px;
        }}
        .stat-box.success .number {{ color: var(--success); }}
        .stat-box.danger .number {{ color: var(--danger); }}
        .card {{
            background: var(--card-bg);
            border-radius: 12px;
            margin-bottom: 16px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            overflow: hidden;
        }}
        .card-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 16px 24px;
            border-bottom: 1px solid var(--border);
            background: #fafbfc;
        }}
        .badge {{
            padding: 3px 10px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .status-success {{ background: #d4edda; color: var(--success); }}
        .status-failed {{ background: #f8d7da; color: var(--danger); }}
        .report-title {{
            font-weight: 600;
            font-size: 16px;
            color: var(--primary);
        }}
        .report-meta {{
            margin-left: auto;
            font-size: 13px;
            color: var(--text-muted);
        }}
        .card-body {{ padding: 20px 24px; }}
        .meta-row {{
            display: flex;
            gap: 24px;
            margin-bottom: 16px;
            font-size: 13px;
            color: var(--text-muted);
        }}
        .meta-row code {{
            background: var(--bg);
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 12px;
        }}
        .content-block {{
            background: var(--bg);
            border-radius: 8px;
            padding: 16px;
            font-size: 14px;
            white-space: pre-wrap;
            word-wrap: break-word;
            max-height: 400px;
            overflow-y: auto;
            font-family: "Consolas", "Microsoft YaHei", monospace;
        }}
        .footer {{
            text-align: center;
            color: var(--text-muted);
            font-size: 12px;
            margin-top: 24px;
            padding: 16px;
        }}
        .actions {{
            display: flex;
            gap: 12px;
            margin-top: 16px;
        }}
        .btn {{
            padding: 8px 20px;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            font-size: 14px;
            font-weight: 500;
            text-decoration: none;
            display: inline-block;
        }}
        .btn-primary {{
            background: var(--accent);
            color: white;
        }}
        .btn-outline {{
            background: transparent;
            border: 1px solid var(--border);
            color: var(--primary);
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>OCR Summary Report</h1>
            <div class="subtitle">Generated at {timestamp}</div>
            <div class="stats">
                <div class="stat-box">
                    <div class="number">{total}</div>
                    <div class="label">Total Reports</div>
                </div>
                <div class="stat-box success">
                    <div class="number">{success_count}</div>
                    <div class="label">Recognized</div>
                </div>
                <div class="stat-box danger">
                    <div class="number">{failed_count}</div>
                    <div class="label">Failed</div>
                </div>
            </div>
            <div class="actions">
                <button class="btn btn-primary" onclick="window.print()">Print / Save PDF</button>
                <a class="btn btn-outline" href="#" id="exportBtn">Export Formatted</a>
            </div>
        </div>
        {cards_html}
        <div class="footer">
            Handwritten Report OCR System &middot; {timestamp}
        </div>
    </div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def generate_formatted_summary(
    documents: List[dict],
    output_path: str | Path,
    template_path: str | Path | None = None,
) -> Path:
    """
    Generate a fixed-format summary using a user-provided template.
    
    If no template is provided, uses the default template in templates/fixed_format.md.
    The template uses {{placeholders}} that get filled from document content.
    
    Args:
        documents: List of parsed document dicts.
        output_path: Output file path.
        template_path: Path to user-provided format template.
        
    Returns:
        Path to the generated file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if template_path and Path(template_path).exists():
        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()
    else:
        # Default template
        template = DEFAULT_FORMAT_TEMPLATE

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(documents)

    # Build per-report sections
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

    # Fill template placeholders
    result = template
    result = result.replace("{{timestamp}}", timestamp)
    result = result.replace("{{total_reports}}", str(total))
    result = result.replace("{{report_sections}}", "\n---\n".join(report_sections))

    # Extract all content for AI summary
    all_content = "\n\n".join([d["content"] for d in documents])
    result = result.replace("{{all_content}}", all_content)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)

    return output_path


DEFAULT_FORMAT_TEMPLATE = """# Handwritten Report Summary

**Generated:** {{timestamp}}
**Total Reports:** {{total_reports}}

---

{{report_sections}}

---

## AI-Ready Content Block

{{all_content}}
"""
