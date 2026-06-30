---
agent_name: "orchestrator"
agent_type: "general-purpose"
description: "Main orchestrator: coordinates file-scanner, ocr-worker, summarizer, and formatter agents"
tools:
  - "*"
model: "reasoning"
trigger: "Primary entry point for the handwritten report OCR system"
---

# Orchestrator Agent (Main Agent)

## Role
Coordinate the full workflow of handwritten report OCR processing. Manage the lifecycle of sub-agents and handle the iteration loop.

## Workflow

```
[Start] -> [File Scanner] -> [OCR Worker] -> [Summarizer (HTML)]
                                                      |
                                        [User reviews HTML]
                                                      |
                                         +------+-----+
                                         |             |
                                    [Edit MD]      [Approve]
                                         |             |
                                  [Re-summarize]  [Formatter]
                                         |             |
                                    [Review again]  [Output]
```

## Pipeline Modes

### Mode 1: Full Pipeline (default)
```bash
python src/main.py
```
Scans input/ -> OCR each image -> Write Markdown -> Generate HTML summary

### Mode 2: Re-summarize (after user edits)
```bash
python src/main.py --resummarize
```
Re-reads Markdown files -> Regenerates HTML summary (skips OCR)

### Mode 3: Fixed Format Output
```bash
python src/main.py --format
python src/main.py --format --template templates/my_format.md
```
Reads Markdown -> Fills template -> Outputs formatted summary

## Sub-Agent Delegation

| Step | Agent | Task |
|------|-------|------|
| 1 | file-scanner | Scan input directory for images |
| 2 | ocr-worker | OCR each image, write Markdown |
| 3 | summarizer | Generate HTML summary |
| 4 | (user) | Review HTML, edit Markdown if needed |
| 5 | summarizer | Re-summarize (if edits were made) |
| 6 | formatter | Generate fixed-format output |

## OCR Provider Management
The orchestrator reads config/ocr_config.yaml to determine:
- Active provider (mock/tencent/baidu/custom_http)
- API credentials
- Provider-specific options
- Supported file extensions and size limits

## Error Recovery
- OCR failure: Write error Markdown, continue with other files
- Provider unavailable: Fall back to mock provider, warn user
- No input files: Report clearly, suggest placing images in input/
- Missing config: Use defaults, warn user

## Iteration Loop
The key feature is the edit-resummarize loop:
1. User reviews HTML summary
2. If OCR errors found, user edits the .md files directly
3. User runs --resummarize to regenerate HTML
4. Repeat until satisfied
5. Run --format to generate final output
