---
name: resume-builder
description: >-
  Generate polished, print-ready A4 PDF and standalone HTML resumes from structured JSON data using pluggable visual templates, or extend the template library with new styles.
  Use this skill whenever the user asks to create, format, typeset, beautify, or export a resume/CV to PDF or HTML, apply or switch a resume template, update resume layout/styling, or add a new resume template into their skill library — even if they just say "把简历导出 PDF", "套一下我的简历模板", or "再加一个简历模板".
---

# Resume Builder (Multi-Template PDF & HTML)

A modular, multi-template resume generator built around clean semantic HTML, calibrated monochrome print CSS, and deterministic headless-Chrome A4 PDF export.

## Directory Layout

```text
resume-builder/
├── SKILL.md                     # Workflow, template catalog, and extension guide
├── scripts/
│   └── render_resume.py         # Pure-stdlib Python renderer (JSON + template -> HTML + PDF)
├── references/
│   └── data-schema.md           # Structured JSON schema, DOM hooks, and QA checklist
├── examples/
│   ├── sample-resume.json       # Fictional senior engineer sample resume data
│   └── previews/                # Rendered PNG previews for each built-in template
└── templates/
    └── <template-id>/           # Pluggable template bundle (add new templates here)
        ├── meta.json            # Metadata (id, name, description, layout)
        ├── style.css            # Template stylesheet
        └── template.html        # HTML shell with {{TITLE}}, {{STYLE}}, {{BODY}}
```

## Available Templates

Run `python3 <skill-dir>/scripts/render_resume.py --list-templates` to inspect all installed templates dynamically.

| Template ID | Name | Layout Strategy | Visual Character |
| --- | --- | --- | --- |
| `swiss-mono` | 瑞士极简黑白单栏风 *(Default)* | `single-flow` | Calibrated Zinc monochrome (`#18181B`–`#E4E4E7`), uniform integer `1px` dual-color section rules, 2-column CSS Grid skills, monospace dates/URLs, subtle left-bordered project outcomes. |
| `swiss-rail` | 瑞士左栏索引风 | `swiss-rail` | Asymmetric left-rail margin grid (`64px` section index + aligned right spine), double-rule header, crisp architectural rhythm. |
| `editorial-spine` | 现代黑白刊物风 | `single-flow` | Bold `3px` dark ink top spine, chapter rules, ruled skills table, subtly desaturated portrait, and `#F5F5F5` tinted outcome strips. |
| `pure-air` | 纯净负空间极简风 | `single-flow` | Ultra-minimal lineless typography relying solely on generous whitespace, wide-tracked calm headings, and weight/grayscale hierarchy. |
| `charcoal-spec` | 深炭页眉工程极简风 | `paged-spec` | Compact full-bleed `#18181B` charcoal masthead band, geometric square section markers, page-2 running header, and high-contrast spec typography. |

## Core Workflow: Generating a Resume PDF

### 1. Prepare Structured Resume Data (JSON)
Read `references/data-schema.md` for the exact JSON schema and writing hygiene rules (avoid AI clichés, keep consistent zero-padded dates like `2026.09`, keep inline bolding restrained with `**...**`).

Convert the user's resume content (from Markdown, PDF, or conversation) into a clean JSON file (e.g., `resume.json`).
- Omit `targetRole` unless the user explicitly asks to display a target position in the header.
- Set `"pageBreakBefore": true` on the first project that should start Page 2 so projects never split awkwardly across pages.
- If the user wants a portrait image included, pass it via `--avatar <image>`. Omit `--avatar` for a clean text-only header.

### 2. Select Template & Render HTML + PDF
Run the bundled renderer script (requires Python 3 and Google Chrome / Chromium on macOS or Linux):

```bash
python3 <skill-dir>/scripts/render_resume.py \
  --data /path/to/resume.json \
  --template swiss-mono \
  --avatar /path/to/avatar.jpg \
  --out-html /path/to/resume.html \
  --out-pdf /path/to/resume.pdf
```

Options:
- `--template <id>`: Template folder name under `templates/` (default: `swiss-mono`).
- `--avatar <path>`: Optional portrait image (`.jpg` / `.png` / `.webp`); embedded as base64 so the HTML is self-contained.
- `--out-html <path>`: Optional path for editable standalone HTML (defaults to sibling `.html` next to `--out-pdf`).
- `--out-pdf <path>`: Output PDF path. If omitted, only HTML is written.
- `--list-templates`: List all available templates from `templates/*/meta.json`.

### 3. Visual QA (Always Verify Before Delivering)
Never deliver a generated PDF without inspecting its rendered pages. Open the exported PDF (using `read_file` on the PDF or rasterizing pages) and verify:
1. **Page budget**: Matches the target page count (1 page for <3 YoE, 2 pages for 5+ YoE) with balanced whitespace (~82%–95% fill per page) and zero stray overflow page.
2. **Clean pagination**: Zero orphan section headings at page bottom and zero single-character orphan line wraps.
3. **Stroke & alignment hygiene**: All divider rules render at identical integer pixel thickness (avoid fractional `0.5px` / `0.75px` / `1.5px` borders that jitter in PDF viewers), and all dates align cleanly on the right edge.
4. **Links & facts**: Clickable URLs work, dates are strictly reverse-chronological, and punctuation/date formatting is consistent throughout.

## Adding a New Template

When the user asks to add a new resume style to this skill:

1. Create `templates/<new-template-id>/` with three files:
   - `meta.json`: `{"id": "<new-template-id>", "name": "...", "description": "...", "layout": "single-flow", "defaultPageTarget": 2}`
   - `style.css`: Print-first A4 CSS (`@page { size: A4; ... }`, `@media print`, `-webkit-print-color-adjust: exact`, integer pixel strokes).
   - `template.html`: HTML shell containing `{{TITLE}}`, `{{STYLE}}`, and `{{BODY}}`.
2. Reuse one of the existing `layout` strategies (`single-flow`, `swiss-rail`, `paged-spec`) whenever possible. Only add a new strategy to `LAYOUT_STRATEGIES` in `scripts/render_resume.py` if the template requires a genuinely different DOM structure.
3. Add a row for `<new-template-id>` to the **Available Templates** table above.
4. Render `examples/sample-resume.json` with `--template <new-template-id>` and visually inspect every page before committing.
