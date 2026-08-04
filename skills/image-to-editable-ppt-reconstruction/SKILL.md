---
name: image-to-editable-ppt-reconstruction
description: Reconstruct screenshots, Image2 renders, BP pages, product architecture diagrams, solution pages, tables, charts, and complex infographic images as editable PowerPoint slides. Use when Codex must preserve visual hierarchy while converting readable text, simple graphics, tables, charts, connectors, and reusable components into native PPT elements instead of a full-slide bitmap.
---

# Image To Editable PPT Reconstruction

Rebuild the reference at element level. Keep readable content editable and use raster assets only for photos, textures, complex illustrations, or unresolved artwork.

## Select One Mode

Choose before decomposition:

- `fast`: batch work, repeated BP pages, clear grids, mostly text/shapes, or tight turnaround.
- `hybrid`: default; native structure plus independent source/icon assets.
- `fidelity`: exact visual matching, dense infographics, unusual layering, or explicit pixel-level expectations.

Read [references/reconstruction-modes.md](references/reconstruction-modes.md) for routing and asset-resolution rules.

## Required Workflow

1. Inspect the source
   - Determine source dimensions, target slide ratio, margins, grid, hierarchy, repeated components, and z-order.
   - Verify readable text, numbers, table cells, and labels. Mark uncertain content `review_required`; do not silently invent it.

2. Build `reconstruction-plan.json`
   - Create one record per independently editable or replaceable element.
   - Record `id`, `type`, `bbox`, `z_index`, `editable`, `confidence`, `reconstruction`, style, grouping, and asset provenance.
   - Reuse component IDs for repeated headers, cards, icons, legends, and navigation.
   - Follow [references/reconstruction-plan.md](references/reconstruction-plan.md).

3. Validate before rendering

```powershell
python scripts/validate_reconstruction_plan.py reconstruction-plan.json
```

   - Stop on duplicate IDs, out-of-canvas boxes, missing text, invalid strategies, or a full-slide bitmap masquerading as reconstruction.

4. Resolve assets once
   - Prefer source SVG/PNG assets supplied or owned by the user.
   - Search a local icon manifest before generating anything.
   - Use native PowerPoint geometry for simple shapes and diagrams.
   - Preserve a source icon as an independent image when rights allow and vector/native reconstruction would reduce fidelity.
   - Use image generation only for missing complex art or icons that cannot be matched, traced, or independently extracted.
   - Never use generated text inside raster assets.
   - When a manifest entry has `themeable_svg`, use it as `preferred_path` for theme-colored slides; use the original PNG only when its fixed gradient or multicolor treatment is intentional.
   - Themeable SVG files must contain native paths and must not hide an embedded raster image.

```powershell
python scripts/build_icon_manifest.py <icon-folder> --output icon-manifest.json
python scripts/search_icon_pack.py icon-manifest.json "AI 芯片 控制" --topn 8
python scripts/manage_icon_library.py make-themeable <library-folder>
```

   - 对新 PPT 的文本驱动素材需求，可先用 `ppt-workflow asset-plan request.json` 审核路由；确认后用 `ppt-workflow asset-pipeline request.json --provider openai` 执行“本地复用 → 缺失生成 → 自动 QA → SVG 化 → 临时层入库 → 页面绑定”。
   - GitHub 批量生成必须从 Actions Secret 读取 API Key，提交独立 `codex/generated-assets-*` 分支并创建草稿 PR；不得直接写入 `main`。
   - 自动候选 QA 不能替代联系表和最终 PPT 的人工视觉复核。

5. Render with `@oai/artifact-tool`
   - Use native text for all readable content.
   - Use native shapes for panels, lines, arrows, cards, simple diagrams, and table structures.
   - Use native tables/charts when source values are known.
   - Create connectors before nodes so edges remain behind nodes.
   - Place independent image assets only after structural elements are stable.
   - Group and name related elements by semantic component.

6. Run QA
   - Render every slide to PNG and inspect at full size.
   - Compare source and preview with `scripts/compare_reconstruction.py`.
   - When OfficeCLI is available, run OpenXML validation, issue scanning, structural statistics, and contact-sheet rendering.
   - Re-import the final PPTX and check overflow, clipping, z-order, font substitution, and openability.
   - Follow [references/qa-and-local-repair.md](references/qa-and-local-repair.md).

```powershell
ppt-workflow office-audit reconstructed.pptx --render-contact-sheet
```

7. Repair locally
   - Record failing element IDs and failure codes.
   - Rebuild only affected text, icon, group, or region.
   - Reuse cached components and resolved assets; do not restart the whole slide unless the grid or coordinate mapping is wrong.

## Non-Negotiable Rules

- Do not use the reference image as the final full-slide background.
- Do not regenerate an icon when a suitable source or icon-pack asset exists.
- Do not estimate chart/table values without marking them as estimates in reconstruction notes.
- Do not flatten editable text, tables, simple charts, or diagrams into images.
- Do not declare success from JSON checks alone; preview judgment wins.
- Preserve the source file and deliver a distinct PPTX.

## Delivery Standard

Deliver the PPTX and state:

- selected mode;
- elements retained as independent bitmaps;
- native text/shape/table/chart coverage;
- unresolved or estimated content;
- preview, OfficeCLI, import, overflow, and openability results.
