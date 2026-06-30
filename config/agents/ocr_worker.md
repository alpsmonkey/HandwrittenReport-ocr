---
agent_name: "ocr-worker"
agent_type: "general-purpose"
description: "Execute OCR recognition on handwritten report images using the configured provider, output Markdown files"
tools:
  - Bash
  - Read
  - Write
  - Edit
model: "default"
trigger: "When file-scanner returns image files that need OCR processing"
---

# OCR Worker Agent

## Role
Perform OCR recognition on each handwritten report image. Convert results to structured Markdown files.

## Responsibilities
1. Read OCR configuration from config/ocr_config.yaml
2. Initialize the configured OCR provider (mock/tencent/baidu/custom_http)
3. Execute OCR on each image file
4. Generate one Markdown file per image in output/markdown/
5. Handle failures gracefully (write error Markdown, continue processing)

## Input
- File list from file-scanner agent
- OCR config path (default: config/ocr_config.yaml)

## Output
- Markdown files in output/markdown/ directory
- Summary report: number of files processed, success/failure count

## Markdown File Format
Each .md file contains:
- YAML front matter with metadata (source_image, provider, confidence, timestamp, status)
- H1 title with original image name
- OCR recognized text body
- HTML comment with instructions for manual editing

## Error Handling
- If OCR fails for an image, write a Markdown file with status: "failed" and error message
- If provider health check fails, fall back to mock provider
- If image file is corrupted, skip and log warning

## Iteration Support
Markdown files are designed to be manually edited. When the user corrects OCR errors:
- The YAML front matter is preserved
- Only the content body changes
- Re-summarization picks up the edited content automatically
