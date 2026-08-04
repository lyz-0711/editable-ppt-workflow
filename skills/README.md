# PPT Skills

This folder stores repository copies of the PPT workflow skills used by this project.

## Included Skills

| Folder | Purpose |
| --- | --- |
| `01-Codex导演-PPT大纲与视觉方案` | Plan a fresh PPT deck before generation: audience, narrative, slide-by-slide strategy, visual language, editable delivery rules, and QA criteria. |
| `02-Image2渲染-整页PPT视觉图生成` | Generate Image2 or image-model visual references for PPT slides, hero pages, style boards, and visual mockups before editable reconstruction. |
| `image-to-editable-ppt-reconstruction` | Rebuild screenshots, BP pages, architecture diagrams, template pages, or Image2 references through fast, hybrid, or fidelity modes. |

## Recommended Usage

- Use skill 01 before creating or rebuilding any PPT.
- Use skill 02 only when generated visual references or Image2 assets are needed.
- Use `image-to-editable-ppt-reconstruction` when a raster image, screenshot, full-slide visual, or template page must be reconstructed as editable PowerPoint.
- When OfficeCLI is installed, use the repository `office-audit` command after export for OpenXML validation, issue scanning, structural statistics, and an independent contact-sheet preview.

## Syncing To Codex

To make these skills available to Codex on this machine, copy each folder into:

```text
%USERPROFILE%\.codex\skills
```

The repository copies are intended to be the portable source of truth for this PPT workflow.
