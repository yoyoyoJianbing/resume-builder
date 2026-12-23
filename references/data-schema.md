# Resume Data Schema & Template Contract

## 1. JSON Schema (`resume.json`)

Every field except `name` is optional so templates adapt gracefully to different seniority levels and preferences. Inline emphasis inside strings supports `**bold**` (converted safely to `<strong>...</strong>` after HTML escaping).

```json
{
  "name": "林知远",
  "targetRole": "",
  "meta": ["28岁", "本科", "6年开发经验"],
  "contacts": ["13800001234", "linzhiyuan@example.com"],
  "summary": [
    "6 年 Web 与全栈开发经验，近 3 年专注 AI 应用与复杂交互产品研发……"
  ],
  "skills": [
    {
      "category": "AI 应用工程",
      "items": "熟悉 Agent 工作流编排、Tool Calling、结构化输出与自动化评测……"
    }
  ],
  "experiences": [
    {
      "company": "星云互动科技有限公司",
      "role": "全栈开发工程师",
      "period": "2023.03 - 至今",
      "description": "",
      "bullets": [
        "担任核心协作产品主力研发……"
      ]
    }
  ],
  "projects": [
    {
      "name": "FlowCraft · 可视化工作流平台",
      "subtitle": "核心开发",
      "url": "https://flowcraft.example.com",
      "urlLabel": "flowcraft.example.com",
      "period": "2024.06 - 至今",
      "background": "面向研发与运营团队的可视化自动化编排平台……",
      "techStack": "React、TypeScript、Node.js、PostgreSQL、Docker",
      "bullets": [
        "基于 **React Flow** 设计可视化节点画布与实时调试面板……"
      ],
      "outcome": "已上线并服务内部多个业务线，沉淀 **150+ 个自动化测试文件**。",
      "pageBreakBefore": false
    }
  ],
  "education": [
    {
      "school": "华东理工大学",
      "major": "软件工程（本科）",
      "period": "2016.09 - 2020.06"
    }
  ]
}
```

### Field Notes
- `targetRole`: Leave empty or omit to hide target position in the header.
- `meta` & `contacts`: Phone numbers and emails belong in `contacts` so monospace styling applies cleanly.
- `experiences[]`: Use `description` for a single-paragraph entry or `bullets` for a numbered list (both supported).
- `projects[].pageBreakBefore`: Set `true` on the first project of Page 2 to guarantee clean pagination with zero split cards.
- `projects[].url` / `urlLabel`: Optional clickable link in PDF; if `urlLabel` is omitted, the protocol prefix (`https://`) is stripped automatically.
- `projects[].background` / `outcome`: Optional; early or concise projects can omit them cleanly.

## 2. Layout Strategies & DOM Hooks

Templates specify `"layout"` in `meta.json` (`single-flow`, `swiss-rail`, or `paged-spec`).

### Shared DOM Hooks (`single-flow` & `swiss-rail`)
- `.page-container`: Root sheet wrapper
- `.header` / `.header.no-avatar`, `.header-left`, `.name`, `.role-target`, `.meta-group`, `.meta-line`, `.meta-contact`, `.meta-sep`, `.avatar-box`
- `.section`, `.section-header`, `.section-title`, `.section-rule`, `.section-rule-dark`, `.section-rule-light`
- `.rail-section`, `.rail-label`, `.rail-label-muted`, `.rail-body` (used by `swiss-rail`)
- `ol.clean-list`: Numbered prose lists
- `.skill-grid`, `.skill-cat`, `.skill-val`: 2-column skill rows
- `.exp-item`, `.item-header`, `.item-left`, `.item-title`, `.item-divider`, `.item-sub`, `.item-link`, `.item-date`, `.exp-desc`
- `.project-item`, `.page2-start`, `.page2-item`, `.project-meta-row`, `.tech-stack`, `.label`, `.project-outcome`
- `.edu-section`, `.edu-row`

### `paged-spec` Extra Hooks
- `.page`: Explicit A4 page container
- `.top-band`, `.band-name`, `.band-role`, `.band-meta`, `.band-avatar`, `.body-pad`, `.body-pad-p2`, `.p2-running`, `.sec-head`, `.sec-sq`, `.sec-rule`

## 3. Print CSS Best Practices (Preventing Common PDF Artifacts)

1. **Integer stroke weights only**: Always use `1px`, `2px`, or `3px` for borders and rules. Fractional borders (`0.5px`, `0.75px`, `1.5px`) combined with overlapping `::after` offsets cause inconsistent thickness across PDF viewers due to subpixel snapping.
2. **Exact color printing**: Include `-webkit-print-color-adjust: exact; print-color-adjust: exact;` on `html, body` so light fills and custom neutral ink shades print faithfully.
3. **Avoid pure `#000000`**: Use calibrated charcoal/zinc ink (`#18181B` / `#27272A`) for comfortable reading on both screens and laser prints.
4. **Prevent orphan headings**: Keep `page-break-after: avoid; break-after: avoid;` on headers and `break-inside: avoid` on `.exp-item` / `.project-item`.
5. **Left-aligned CJK+Latin mixed text**: Use `text-align: left` rather than `justify` on mixed Chinese-English technical bullets to avoid awkward inter-character stretching.
