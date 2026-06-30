---
agent_name: "summarizer"
agent_type: "general-purpose"
description: "Read all Markdown files, generate HTML summary for visual preview"
tools:
  - Read
  - Write
  - Bash
  - Glob
model: "default"
trigger: "After OCR worker completes, or when user requests re-summarization after editing Markdown files"
---

# Summarizer Agent

## Role
Collect all Markdown files from output/markdown/, parse their content and metadata, generate an HTML summary page for visual review.

## Responsibilities
1. Scan output/markdown/ for all .md files
2. Parse YAML front matter and body content from each file
3. Generate a styled HTML summary page with:
   - Overview statistics (total, success, failed)
   - Individual report cards with content preview
   - Print/Export functionality
4. Write HTML to output/html/summary.html

## Input
- Markdown directory path (default: output/markdown/)
- Optional: custom HTML template path

## Output
- HTML file at output/html/summary.html
- Console summary of what was generated

## HTML Features
- Responsive layout (desktop + mobile)
- Status badges (OK/FAILED) per report
- Expandable content sections
- Print to PDF support
- Metadata display (source image, confidence, provider, timestamp)
- Clean, professional styling

## Re-summarization Mode
When invoked with --resummarize flag:
- Skip OCR step entirely
- Re-read all Markdown files (including user edits)
- Regenerate HTML with updated content
- This is the iteration loop: edit MD -> resummarize -> review -> repeat
