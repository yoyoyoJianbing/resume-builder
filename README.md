# resume-builder

A modular, multi-template **Agent Skill** & pure-Python CLI for generating clean, print-ready **A4 PDF** and standalone **HTML** resumes from structured JSON data.

Built for engineers and product builders who want restrained, high-craft monochrome typography without wrestling with Word/Figma layouts or bloated PDF toolchains.

## Built-in Monochrome Templates

All 5 templates use calibrated neutral palettes (no pure `#000000`, no neon accents), strict integer `1px/2px/3px` rules to prevent PDF subpixel jitter, clickable URLs, optional base64-inlined portraits, and clean A4 pagination.

| `swiss-mono` (Default) | `swiss-rail` | `editorial-spine` |
| :---: | :---: | :---: |
| 瑞士极简黑白单栏风 | 瑞士左栏索引风 | 现代黑白刊物风 |
| <img src="examples/previews/swiss-mono.png" width="260" alt="swiss-mono preview" /> | <img src="examples/previews/swiss-rail.png" width="260" alt="swiss-rail preview" /> | <img src="examples/previews/editorial-spine.png" width="260" alt="editorial-spine preview" /> |

| `pure-air` | `charcoal-spec` |
| :---: | :---: |
| 纯净负空间极简风 | 深炭页眉工程极简风 |
| <img src="examples/previews/pure-air.png" width="260" alt="pure-air preview" /> | <img src="examples/previews/charcoal-spec.png" width="260" alt="charcoal-spec preview" /> |

## Install as an Agent Skill

Works with **Claude Code**, **Codex**, **Antigravity**, and any agent supporting the `SKILL.md` standard.

```bash
# Option 1: Install via skills CLI
npx skills add yoyoyoJianbing/resume-builder

# Option 2: Clone directly into your shared skills directory
git clone https://github.com/yoyoyoJianbing/resume-builder.git ~/.agents/skills/resume-builder
```

## CLI Usage

Requires **Python 3** (stdlib only, zero third-party packages) and local **Google Chrome / Chromium** for PDF export.

```bash
# 1. List installed templates
python3 scripts/render_resume.py --list-templates

# 2. Render sample resume to standalone HTML + A4 PDF
python3 scripts/render_resume.py \
  --data examples/sample-resume.json \
  --template swiss-mono \
  --avatar examples/sample-avatar.svg \
  --out-html dist/resume.html \
  --out-pdf dist/resume.pdf

# 3. Render without portrait (text-only header)
python3 scripts/render_resume.py \
  --data examples/sample-resume.json \
  --template pure-air \
  --out-pdf dist/resume-pure-air.pdf
```

## Project Structure

```text
resume-builder/
├── SKILL.md                     # Agent skill instructions & workflow
├── scripts/
│   └── render_resume.py         # Pluggable multi-template renderer (JSON -> HTML + PDF)
├── references/
│   └── data-schema.md           # JSON schema, DOM hooks, and print CSS checklist
├── examples/
│   ├── sample-resume.json       # Fictional senior engineer sample resume
│   ├── sample-avatar.svg        # Minimal placeholder avatar
│   └── previews/                # Rendered Page-1 PNG previews of all templates
└── templates/
    ├── swiss-mono/              # Single-flow uniform 1px monochrome
    ├── swiss-rail/              # Asymmetric left-rail index grid
    ├── editorial-spine/         # 3px dark spine editorial monograph
    ├── pure-air/                # Lineless negative-space minimalist
    └── charcoal-spec/           # Compact charcoal header engineering spec
```

## Adding Your Own Template

Templates are auto-discovered from `templates/<template-id>/` — no Python changes required for CSS-only variants:

1. Create `templates/<your-template>/` containing:
   - `meta.json` (`id`, `name`, `description`, `layout`: `"single-flow"` | `"swiss-rail"` | `"paged-spec"`)
   - `style.css` (A4 `@page` rules + `@media print`)
   - `template.html` (HTML shell with `{{TITLE}}`, `{{STYLE}}`, `{{BODY}}`)
2. Register it in `SKILL.md` and verify with:
   ```bash
   python3 scripts/render_resume.py --list-templates
   python3 scripts/render_resume.py --data examples/sample-resume.json --template <your-template> --out-pdf test.pdf
   ```

See [references/data-schema.md](references/data-schema.md) for the complete JSON schema and DOM hook contract.

## License

MIT
