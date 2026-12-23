#!/usr/bin/env python3
"""
Pluggable multi-template resume renderer (JSON -> standalone HTML + A4 PDF).

Templates live under ../templates/<template-id>/ with:
  - meta.json      (id, name, description, layout)
  - style.css      (print-ready stylesheet)
  - template.html  (HTML shell with {{TITLE}}, {{STYLE}}, {{BODY}})

Layout strategies:
  - single-flow: Linear single-column flow (swiss-mono, editorial-spine, pure-air)
  - swiss-rail:  Asymmetric left-rail index grid (swiss-rail)
  - paged-spec:  Explicit page containers with dark top band & page-2 header (charcoal-spec)
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


def discover_templates() -> dict[str, dict[str, Any]]:
    """Scan templates/ and return metadata keyed by template id."""
    registry: dict[str, dict[str, Any]] = {}
    if not TEMPLATES_DIR.is_dir():
        return registry
    for entry in sorted(TEMPLATES_DIR.iterdir()):
        meta_path = entry / "meta.json"
        if entry.is_dir() and meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            tid = meta.get("id") or entry.name
            meta["id"] = tid
            meta["dir"] = entry
            registry[tid] = meta
    return registry


def format_inline(text: str) -> str:
    """Escape HTML and convert **text** markers to <strong>text</strong>."""
    escaped = html.escape(str(text), quote=False)
    return BOLD_RE.sub(r"<strong>\1</strong>", escaped)


def load_avatar_data_uri(avatar_path: str | None) -> str | None:
    """Read an image file and encode it as an inline data URI."""
    if not avatar_path:
        return None
    path = Path(avatar_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Avatar image not found: {path}")
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


# ---------------------------------------------------------------------------
# Shared content block builders (reused across all layout strategies)
# ---------------------------------------------------------------------------

def render_bullets(items: list[str]) -> str:
    if not items:
        return ""
    lis = "".join(f"<li>{format_inline(item)}</li>" for item in items)
    return f'<ol class="clean-list">{lis}</ol>'


def render_skill_grid(skills: list[dict[str, Any]]) -> str:
    if not skills:
        return ""
    rows = "".join(
        f'<div class="skill-cat">{html.escape(s["category"])}</div>'
        f'<div class="skill-val">{format_inline(s["items"])}</div>'
        for s in skills
    )
    return f'<div class="skill-grid">{rows}</div>'


def render_experience_blocks(exps: list[dict[str, Any]]) -> str:
    blocks = []
    for exp in exps:
        company = html.escape(exp.get("company", ""))
        role = html.escape(exp.get("role", ""))
        period = html.escape(exp.get("period", ""))
        sub_html = (
            f'<span class="item-divider">/</span><span class="item-sub">{role}</span>'
            if role
            else ""
        )
        desc = exp.get("description") or ""
        desc_html = f'<div class="exp-desc">{format_inline(desc)}</div>' if desc else ""
        bullets_html = render_bullets(exp.get("bullets") or [])
        blocks.append(
            '<div class="exp-item">'
            '<div class="item-header">'
            f'<div class="item-left"><span class="item-title">{company}</span>{sub_html}</div>'
            f'<span class="item-date">{period}</span>'
            "</div>"
            f"{desc_html}{bullets_html}"
            "</div>"
        )
    return "".join(blocks)


def render_project_card(proj: dict[str, Any], extra_classes: list[str] | None = None) -> str:
    classes = ["project-item"] + (extra_classes or [])
    name = html.escape(proj.get("name", ""))
    subtitle = html.escape(proj.get("subtitle", ""))
    period = html.escape(proj.get("period", ""))
    url = proj.get("url") or ""
    url_label = proj.get("urlLabel") or re.sub(r"^https?://", "", url)

    sub_html = (
        f'<span class="item-divider">/</span><span class="item-sub">{subtitle}</span>'
        if subtitle
        else ""
    )
    link_html = (
        f'<a class="item-link" href="{html.escape(url, quote=True)}">'
        f"{html.escape(url_label)}</a>"
        if url
        else ""
    )
    bg = proj.get("background") or ""
    bg_html = (
        f'<div class="project-meta-row"><span class="label">项目背景：</span>'
        f"{format_inline(bg)}</div>"
        if bg
        else ""
    )
    stack = proj.get("techStack") or ""
    stack_html = (
        f'<div class="tech-stack"><span class="label">技术栈：</span>'
        f"{format_inline(stack)}</div>"
        if stack
        else ""
    )
    bullets_html = render_bullets(proj.get("bullets") or [])
    outcome = proj.get("outcome") or ""
    outcome_html = (
        f'<div class="project-outcome"><span class="label">项目成果：</span>'
        f"{format_inline(outcome)}</div>"
        if outcome
        else ""
    )
    return (
        f'<div class="{" ".join(classes)}">'
        '<div class="item-header">'
        f'<div class="item-left"><span class="item-title">{name}</span>{sub_html}{link_html}</div>'
        f'<span class="item-date">{period}</span>'
        "</div>"
        f"{bg_html}{stack_html}{bullets_html}{outcome_html}"
        "</div>"
    )


def render_education_rows(edus: list[dict[str, Any]]) -> str:
    rows = []
    for edu in edus:
        school = html.escape(edu.get("school", ""))
        major = html.escape(edu.get("major", ""))
        period = html.escape(edu.get("period", ""))
        major_html = (
            f'<span class="item-divider">/</span><span class="item-sub">{major}</span>'
            if major
            else ""
        )
        rows.append(
            '<div class="edu-row">'
            f'<div class="item-left"><span class="item-title">{school}</span>{major_html}</div>'
            f'<span class="item-date">{period}</span>'
            "</div>"
        )
    return "".join(rows)


def split_projects_by_page(projects: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split projects into Page 1 and Page 2 groups using the first pageBreakBefore marker."""
    page1: list[dict[str, Any]] = []
    page2: list[dict[str, Any]] = []
    in_page2 = False
    for proj in projects:
        if proj.get("pageBreakBefore"):
            in_page2 = True
        (page2 if in_page2 else page1).append(proj)
    return page1, page2


# ---------------------------------------------------------------------------
# Strategy 1: single-flow (swiss-mono, editorial-spine, pure-air)
# ---------------------------------------------------------------------------

def _sf_section(title: str, inner: str, extra_cls: str = "") -> str:
    if not inner:
        return ""
    cls = f"section {extra_cls}".strip()
    header = (
        '<div class="section-header">'
        f'<h2 class="section-title">{html.escape(title)}</h2>'
        '<div class="section-rule">'
        '<span class="section-rule-dark"></span>'
        '<span class="section-rule-light"></span>'
        "</div></div>"
    )
    return f'<section class="{cls}">{header}{inner}</section>'


def render_single_flow(data: dict[str, Any], avatar_uri: str | None) -> str:
    name = html.escape(data.get("name", ""))
    target_role = data.get("targetRole") or ""
    meta = data.get("meta") or []
    contacts = data.get("contacts") or []
    sep = '<span class="meta-sep">/</span>'

    role_html = f'<span class="role-target">{html.escape(target_role)}</span>' if target_role else ""
    meta_html = (
        '<div class="meta-line">' + sep.join(f"<span>{html.escape(str(m))}</span>" for m in meta) + "</div>"
        if meta
        else ""
    )
    contact_html = (
        '<div class="meta-line meta-contact mono">'
        + sep.join(f"<span>{html.escape(str(c))}</span>" for c in contacts)
        + "</div>"
        if contacts
        else ""
    )
    avatar_html = f'<div class="avatar-box"><img src="{avatar_uri}" alt="{name}" /></div>' if avatar_uri else ""
    header_cls = "header" if avatar_uri else "header no-avatar"
    header = (
        f'<header class="{header_cls}">'
        '<div class="header-left">'
        f'<div class="name-row"><div class="name">{name}</div>{role_html}</div>'
        f'<div class="meta-group">{meta_html}{contact_html}</div>'
        "</div>"
        f"{avatar_html}</header>"
    )

    proj_cards = []
    on_p2 = False
    for proj in data.get("projects") or []:
        if proj.get("pageBreakBefore"):
            on_p2 = True
        extras = (["page2-item"] if on_p2 else []) + (["page2-start"] if proj.get("pageBreakBefore") else [])
        proj_cards.append(render_project_card(proj, extras))

    parts = [
        header,
        _sf_section("个人优势", render_bullets(data.get("summary") or [])),
        _sf_section("专业技能", render_skill_grid(data.get("skills") or [])),
        _sf_section("工作经历", render_experience_blocks(data.get("experiences") or [])),
        _sf_section("项目经历", "".join(proj_cards)),
        _sf_section("教育背景", render_education_rows(data.get("education") or []), "edu-section"),
    ]
    return "\n".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# Strategy 2: swiss-rail (Asymmetric left-rail index grid)
# ---------------------------------------------------------------------------

def _rail_section(label: str, inner: str, extra_cls: str = "", muted_label: bool = False) -> str:
    if not inner:
        return ""
    cls = f"rail-section {extra_cls}".strip()
    lbl = (
        f'<div class="rail-label-muted">{html.escape(label)}</div>'
        if muted_label
        else f'<h2 class="rail-label">{html.escape(label)}</h2>'
    )
    return f'<section class="{cls}">{lbl}<div class="rail-body">{inner}</div></section>'


def render_swiss_rail(data: dict[str, Any], avatar_uri: str | None) -> str:
    name = html.escape(data.get("name", ""))
    target_role = data.get("targetRole") or ""
    all_meta = (data.get("meta") or []) + (data.get("contacts") or [])
    sep = '<span class="meta-sep">·</span>'

    role_html = f'<span class="role-target">{html.escape(target_role)}</span>' if target_role else ""
    meta_html = (
        '<div class="meta-row">' + sep.join(f"<span>{html.escape(str(x))}</span>" for x in all_meta) + "</div>"
        if all_meta
        else ""
    )
    avatar_html = f'<div class="avatar-box"><img src="{avatar_uri}" alt="{name}" /></div>' if avatar_uri else ""
    header_cls = "header" if avatar_uri else "header no-avatar"
    header = (
        f'<header class="{header_cls}">'
        '<div class="header-mark">个人简历</div>'
        '<div class="header-main">'
        f'<div class="name-row"><h1 class="name">{name}</h1>{role_html}</div>'
        f"{meta_html}</div>"
        f"{avatar_html}</header>"
    )

    p1_projs, p2_projs = split_projects_by_page(data.get("projects") or [])
    parts = [
        header,
        _rail_section("个人优势", render_bullets(data.get("summary") or []), "first"),
        _rail_section("专业技能", render_skill_grid(data.get("skills") or [])),
        _rail_section("工作经历", render_experience_blocks(data.get("experiences") or [])),
        _rail_section("项目经历", "".join(render_project_card(p) for p in p1_projs)),
        _rail_section("项目（续）", "".join(render_project_card(p) for p in p2_projs), "page2", muted_label=True),
        _rail_section("教育背景", render_education_rows(data.get("education") or [])),
    ]
    return "\n".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# Strategy 3: paged-spec (charcoal-spec with explicit Page 1 & Page 2 shells)
# ---------------------------------------------------------------------------

def _spec_section(title: str, inner: str, extra_cls: str = "") -> str:
    if not inner:
        return ""
    cls = f"section {extra_cls}".strip()
    head = (
        '<div class="sec-head">'
        '<span class="sec-sq"></span>'
        f'<h2 class="section-title">{html.escape(title)}</h2>'
        '<span class="sec-rule"></span></div>'
    )
    return f'<section class="{cls}">{head}{inner}</section>'


def render_paged_spec(data: dict[str, Any], avatar_uri: str | None) -> str:
    name = html.escape(data.get("name", ""))
    target_role = data.get("targetRole") or ""
    meta = data.get("meta") or []
    contacts = data.get("contacts") or []
    sep = '<span class="band-sep">/</span>'

    items_html = [f"<span>{html.escape(str(m))}</span>" for m in meta] + [
        f'<span class="mono">{html.escape(str(c))}</span>' for c in contacts
    ]
    role_html = f'<span class="band-role">{html.escape(target_role)}</span>' if target_role else ""
    avatar_html = f'<div class="band-avatar"><img src="{avatar_uri}" alt="{name}" /></div>' if avatar_uri else ""
    band_cls = "top-band" if avatar_uri else "top-band no-avatar"

    top_band = (
        f'<header class="{band_cls}">'
        "<div>"
        f'<div class="band-name-row"><h1 class="band-name">{name}</h1>{role_html}</div>'
        f'<div class="band-meta">{sep.join(items_html)}</div>'
        "</div>"
        f"{avatar_html}</header>"
    )

    p1_projs, p2_projs = split_projects_by_page(data.get("projects") or [])
    p1_sections = "\n".join(
        p
        for p in [
            _spec_section("个人优势", render_bullets(data.get("summary") or [])),
            _spec_section("专业技能", render_skill_grid(data.get("skills") or [])),
            _spec_section("工作经历", render_experience_blocks(data.get("experiences") or [])),
            _spec_section("项目经历", "".join(render_project_card(p) for p in p1_projs)),
        ]
        if p
    )
    page1_html = f'<div class="page">{top_band}<div class="body-pad">{p1_sections}</div></div>'

    edu_html = _spec_section("教育背景", render_education_rows(data.get("education") or []), "edu-section")
    if not p2_projs:
        # Single-page resume fallback
        return f'<div class="page">{top_band}<div class="body-pad">{p1_sections}{edu_html}</div></div>'

    p2_cards = "".join(render_project_card(p, ["page2-item"]) for p in p2_projs)
    p2_running = (
        '<div class="p2-running">'
        f"<span><strong>{name}</strong> · 项目经历与教育背景</span>"
        '<span class="mono">02 / 02</span></div>'
    )
    page2_html = (
        '<div class="page"><div class="body-pad-p2">'
        f"{p2_running}"
        f'<section class="section">{p2_cards}</section>'
        f"{edu_html}"
        "</div></div>"
    )
    return f"{page1_html}\n{page2_html}"


LAYOUT_STRATEGIES: dict[str, Callable[[dict[str, Any], str | None], str]] = {
    "single-flow": render_single_flow,
    "swiss-rail": render_swiss_rail,
    "paged-spec": render_paged_spec,
}


def find_chrome() -> str:
    """Locate a local Chrome or Chromium binary for deterministic PDF printing."""
    for candidate in CHROME_CANDIDATES:
        if os.path.isabs(candidate) and os.path.isfile(candidate):
            return candidate
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    raise RuntimeError(
        "Chrome/Chromium binary not found. Install Google Chrome or Chromium to export PDF."
    )


def export_pdf(html_path: Path, pdf_path: Path) -> None:
    """Print standalone HTML to A4 PDF using headless Chrome."""
    chrome = find_chrome()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_path.resolve()}",
        ],
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Render structured resume JSON into HTML/PDF.")
    parser.add_argument("--list-templates", action="store_true", help="List available resume templates.")
    parser.add_argument("--data", help="Path to structured resume JSON file.")
    parser.add_argument("--template", default="swiss-mono", help="Template ID under templates/.")
    parser.add_argument("--avatar", help="Optional portrait image path to inline as base64.")
    parser.add_argument("--out-html", help="Output standalone HTML path.")
    parser.add_argument("--out-pdf", help="Output A4 PDF path.")
    args = parser.parse_args()

    templates = discover_templates()
    if args.list_templates:
        for tid, meta in templates.items():
            print(f"{tid:16s} | {meta.get('name', tid)} — {meta.get('description', '')}")
        return 0

    if not args.data:
        parser.error("--data is required unless --list-templates is set.")
    if args.template not in templates:
        available = ", ".join(sorted(templates)) or "(none)"
        parser.error(f"Unknown template '{args.template}'. Available: {available}")

    template_meta = templates[args.template]
    template_dir: Path = template_meta["dir"]
    layout_name = template_meta.get("layout", "single-flow")
    layout_fn = LAYOUT_STRATEGIES.get(layout_name)
    if not layout_fn:
        raise ValueError(f"Unsupported layout strategy '{layout_name}' in {args.template}")

    data = json.loads(Path(args.data).expanduser().read_text(encoding="utf-8"))
    avatar_uri = load_avatar_data_uri(args.avatar)

    style_css = (template_dir / "style.css").read_text(encoding="utf-8")
    shell_html = (template_dir / "template.html").read_text(encoding="utf-8")
    body_html = layout_fn(data, avatar_uri)

    title = f"{data.get('name', '简历')} - 简历"
    rendered_html = (
        shell_html.replace("{{TITLE}}", html.escape(title))
        .replace("{{STYLE}}", style_css)
        .replace("{{BODY}}", body_html)
    )

    if not args.out_html and not args.out_pdf:
        parser.error("Provide at least one of --out-html or --out-pdf.")

    html_path = (
        Path(args.out_html).expanduser().resolve()
        if args.out_html
        else Path(args.out_pdf).expanduser().resolve().with_suffix(".html")
    )
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(rendered_html, encoding="utf-8")
    print(f"HTML: {html_path}")

    if args.out_pdf:
        pdf_path = Path(args.out_pdf).expanduser().resolve()
        export_pdf(html_path, pdf_path)
        print(f"PDF:  {pdf_path} ({pdf_path.stat().st_size} bytes)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
