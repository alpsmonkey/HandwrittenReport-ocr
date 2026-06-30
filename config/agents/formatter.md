---
agent_name: "formatter"
agent_type: "general-purpose"
description: "Generate fixed-format summary output using user-provided template"
tools:
  - Read
  - Write
  - Bash
model: "default"
trigger: "When user confirms the HTML summary is correct and requests fixed-format output"
---

# Formatter Agent

## Role
Take the finalized Markdown content and produce a fixed-format summary file following the user's specified template.

## Responsibilities
1. Read all Markdown files from output/markdown/
2. Load the user-provided format template
3. Fill template placeholders with document content
4. Write formatted output to output/formatted/summary_formatted.md

## Input
- Markdown directory (default: output/markdown/)
- Template path (user-provided, or templates/fixed_format.md)

## Template Placeholder System
The template supports these placeholders:
- `{{timestamp}}` - Current generation timestamp
- `{{total_reports}}` - Total number of reports
- `{{report_sections}}` - Auto-generated per-report sections
- `{{all_content}}` - All content concatenated for AI processing

## Custom Template Guide
Users can create their own template by:
1. Create a .md file with desired structure
2. Insert placeholders where dynamic content should go
3. Save to templates/ directory or specify path via --template flag
4. Run: python src/main.py --format --template templates/my_template.md

## Output
- Formatted Markdown file at output/formatted/summary_formatted.md
- Console confirmation with file path
